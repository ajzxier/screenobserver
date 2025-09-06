from fastapi import FastAPI, File, UploadFile, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
import uvicorn
import json
import asyncio
from datetime import datetime
import os
from pathlib import Path
import zipfile
import csv
import io
from typing import List, Dict, Any
from model_handler import model_handler
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="FastVLM Screen Observer API")

# CORS configuration for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5174", "http://127.0.0.1:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
logs = []
websocket_clients = []
frames_dir = Path("frames")
frames_dir.mkdir(exist_ok=True)

@app.on_event("startup")
async def startup_event():
    """Initialize model on startup"""
    logger.info("Starting FastVLM Screen Observer API...")
    model_handler.initialize()

@app.post("/analyze-frame")
async def analyze_frame(file: UploadFile = File(...)):
    """Analyze a screen frame using FastVLM-7B"""
    try:
        # Read image data
        image_bytes = await file.read()
        
        # Generate frame ID
        timestamp = datetime.utcnow()
        frame_id = str(int(timestamp.timestamp() * 1000))
        
        # Save frame (optional)
        frame_path = frames_dir / f"{frame_id}.jpg"
        with open(frame_path, "wb") as f:
            f.write(image_bytes)
        
        # Analyze with model
        analysis = model_handler.analyze_frame(image_bytes)
        
        # Create log entry
        log_entry = {
            "ts": timestamp.isoformat() + "Z",
            "frame_id": frame_id,
            "summary": analysis.get("summary", ""),
            "ui_elements": analysis.get("ui_elements", []),
            "text_snippets": analysis.get("text_snippets", []),
            "risk_flags": analysis.get("risk_flags", []),
            "img_path": str(frame_path.name)
        }
        
        # Store log
        logs.append(log_entry)
        
        # Notify WebSocket clients
        await notify_websocket_clients({
            "type": "new_log",
            "data": log_entry
        })
        
        return log_entry
        
    except Exception as e:
        logger.error(f"Frame analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/logs")
async def get_logs():
    """Return all logs as NDJSON stream"""
    def generate():
        for log in logs:
            yield json.dumps(log) + "\n"
    
    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson",
        headers={"Content-Disposition": "attachment; filename=logs.ndjson"}
    )

@app.get("/logs.json")
async def get_logs_json():
    """Return logs as JSON array"""
    return logs

@app.get("/logs.csv")
async def get_logs_csv():
    """Export logs as CSV"""
    output = io.StringIO()
    
    if logs:
        fieldnames = ["ts", "frame_id", "summary", "ui_elements", "text_snippets", "risk_flags"]
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        
        for log in logs:
            row = {
                "ts": log["ts"],
                "frame_id": log["frame_id"],
                "summary": log["summary"],
                "ui_elements": ", ".join(log["ui_elements"]),
                "text_snippets": " | ".join(log["text_snippets"]),
                "risk_flags": ", ".join(log["risk_flags"])
            }
            writer.writerow(row)
    
    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=logs.csv"}
    )

@app.get("/logs.zip")
async def get_logs_zip():
    """Export logs with thumbnails as ZIP"""
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        # Add logs.json
        zip_file.writestr("logs.json", json.dumps(logs, indent=2))
        
        # Add logs.ndjson
        ndjson_content = "\n".join(json.dumps(log) for log in logs)
        zip_file.writestr("logs.ndjson", ndjson_content)
        
        # Add thumbnails
        for log in logs:
            img_name = log.get("img_path", "")
            if img_name:
                img_path = frames_dir / img_name
                if img_path.exists():
                    zip_file.write(img_path, f"frames/{img_name}")
    
    zip_buffer.seek(0)
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=screen-observer-export.zip"}
    )

@app.websocket("/control")
async def websocket_control(websocket: WebSocket):
    """WebSocket endpoint for real-time control and updates"""
    await websocket.accept()
    websocket_clients.append(websocket)
    
    try:
        while True:
            # Receive commands from client
            data = await websocket.receive_json()
            command = data.get("command")
            
            if command == "get_status":
                await websocket.send_json({
                    "type": "status",
                    "data": {
                        "model_loaded": model_handler.initialized,
                        "log_count": len(logs),
                        "device": getattr(model_handler, 'device', 'unknown')
                    }
                })
            elif command == "clear_logs":
                logs.clear()
                # Clean up frames
                for frame_file in frames_dir.glob("*.jpg"):
                    frame_file.unlink()
                await websocket.send_json({
                    "type": "logs_cleared",
                    "data": {"success": True}
                })
            elif command == "runDemo":
                # Forward to all connected clients (including agent)
                await notify_websocket_clients({
                    "type": "demo_request",
                    "data": {"status": "forwarded"}
                })
            elif command == "broadcast":
                # Agent wants to broadcast a message to all clients
                message = data.get("message", {})
                await notify_websocket_clients(message)
                
    except WebSocketDisconnect:
        websocket_clients.remove(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        if websocket in websocket_clients:
            websocket_clients.remove(websocket)

async def notify_websocket_clients(message: Dict[str, Any]):
    """Notify all connected WebSocket clients"""
    disconnected = []
    for client in websocket_clients:
        try:
            await client.send_json(message)
        except:
            disconnected.append(client)
    
    # Remove disconnected clients
    for client in disconnected:
        if client in websocket_clients:
            websocket_clients.remove(client)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "model_loaded": model_handler.initialized,
        "logs_count": len(logs)
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )