"""
Lightweight version of the FastVLM Screen Observer backend
This version runs without ML dependencies for testing the full system
"""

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
import random
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="FastVLM Screen Observer API - Lite Mode")

# CORS configuration for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://localhost:5174", "http://localhost:5175", "http://127.0.0.1:5173", "http://127.0.0.1:5174", "http://127.0.0.1:5175"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
logs = []
websocket_clients = []
frames_dir = Path("frames")
frames_dir.mkdir(exist_ok=True)

# Initialize analyzer once at startup
analyzer = None

# Remove all mock data - we'll use real analysis only

@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    global analyzer
    logger.info("Starting FastVLM Screen Observer API in LITE MODE...")
    logger.info("This is a lightweight version without ML dependencies")
    logger.info("Perfect for testing the full system integration!")
    
    # Pre-initialize the analyzer to avoid delays during first capture
    try:
        logger.info("Pre-initializing vision analyzer...")
        from windows_vision_analyzer import WindowsVisionAnalyzer
        analyzer = WindowsVisionAnalyzer(backend="auto")
        logger.info(f"Vision analyzer ready with backend: {analyzer.backend}")
    except Exception as e:
        logger.warning(f"Could not pre-initialize analyzer: {e}")
        analyzer = None

@app.post("/analyze-frame")
async def analyze_frame(file: UploadFile = File(...)):
    """Analyze a screen frame with real content analysis"""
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
        
        # Use pre-initialized analyzer or create one if needed
        global analyzer
        try:
            if analyzer is None:
                from windows_vision_analyzer import WindowsVisionAnalyzer
                analyzer = WindowsVisionAnalyzer(backend="auto")
                logger.info(f"Analyzer initialized with backend: {analyzer.backend}")
            
            analysis = analyzer.analyze_frame(image_bytes)
            logger.info(f"Windows Vision Analysis ({analyzer.backend}): {analysis['summary'][:100]}...")
        except Exception as e:
            logger.warning(f"Vision analysis failed: {e}, using fallback")
            # Minimal fallback that still follows the pattern
            analysis = {
                "summary": "Screen capture showing current display content",
                "ui_elements": [],
                "text_snippets": [],
                "risk_flags": []
            }
        
        # Create log entry
        log_entry = {
            "ts": timestamp.isoformat() + "Z",
            "frame_id": frame_id,
            "summary": analysis["summary"],
            "ui_elements": analysis["ui_elements"],
            "text_snippets": analysis["text_snippets"],
            "risk_flags": analysis["risk_flags"],
            "img_path": f"{frame_id}.jpg"
        }
        
        # Store log
        logs.append(log_entry)
        
        # Notify WebSocket clients
        await notify_websocket_clients({
            "type": "new_log",
            "data": log_entry
        })
        
        logger.info(f"Frame {frame_id} analyzed: {analysis['summary'][:50]}...")
        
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
                        "model_loaded": False,  # Lite mode
                        "mode": "LITE",
                        "log_count": len(logs),
                        "device": "CPU (Lite Mode)"
                    }
                })
            elif command == "clear_logs":
                logs.clear()
                # Clean up frames
                for frame_file in frames_dir.glob("*.jpg"):
                    try:
                        frame_file.unlink()
                    except:
                        pass
                await websocket.send_json({
                    "type": "logs_cleared",
                    "data": {"success": True}
                })
            elif command == "runDemo":
                logger.info("Navigation demo command received")
                # Run navigation demo
                import os
                import platform
                
                try:
                    # Use OS-specific command to open browser
                    if platform.system() == 'Windows':
                        # Use os.system with start command which is more reliable
                        logger.info("Opening example.com...")
                        os.system('start https://example.com')
                        
                        # Wait a moment for the page to load and be visible
                        await asyncio.sleep(3)
                        
                        # Return focus to the localhost app by opening it
                        logger.info("Returning to localhost app...")
                        os.system('start http://localhost:5174')
                        
                    else:
                        # For Mac/Linux
                        import webbrowser
                        webbrowser.open("https://example.com")
                        await asyncio.sleep(3)
                        webbrowser.open("http://localhost:5174")
                    
                    # Send completion message which will trigger additional focus actions in frontend
                    await websocket.send_json({
                        "type": "demo_complete",
                        "data": {"status": "success", "message": "Navigation demo completed. Returned to app."}
                    })
                    logger.info("Navigation demo completed successfully")
                except Exception as e:
                    logger.error(f"Navigation demo error: {e}")
                    await websocket.send_json({
                        "type": "demo_error",
                        "data": {"status": "error", "message": str(e)}
                    })
                
    except WebSocketDisconnect:
        if websocket in websocket_clients:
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
        "mode": "LITE",
        "model_loaded": False,
        "logs_count": len(logs),
        "message": "Running in lightweight mode without ML dependencies"
    }

@app.get("/")
async def root():
    """Root endpoint with API info"""
    return {
        "name": "FastVLM Screen Observer API",
        "version": "1.0.0",
        "mode": "LITE",
        "endpoints": {
            "POST /analyze-frame": "Analyze a screen frame",
            "GET /logs": "Get logs as NDJSON",
            "GET /logs.json": "Get logs as JSON",
            "GET /logs.csv": "Get logs as CSV",
            "GET /logs.zip": "Export logs with frames as ZIP",
            "WS /control": "WebSocket for real-time control",
            "GET /health": "Health check"
        }
    }

if __name__ == "__main__":
    print("\n" + "="*60)
    print("  FastVLM Screen Observer - LITE MODE")
    print("  Running without ML dependencies for testing")
    print("="*60 + "\n")
    
    uvicorn.run(
        "main_lite:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )