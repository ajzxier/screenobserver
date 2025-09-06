#!/bin/bash

echo "Starting FastVLM Screen Observer..."
echo ""

# Start Backend
echo "[1/3] Starting Backend (Python FastAPI)..."
(cd server && python main.py) &
BACKEND_PID=$!

sleep 3

# Start Frontend  
echo "[2/3] Starting Frontend (React/Vite)..."
(cd ui && npm run dev) &
FRONTEND_PID=$!

sleep 3

# Start Agent
echo "[3/3] Starting OS Automation Agent..."
(cd agent && node index.js) &
AGENT_PID=$!

echo ""
echo "All services started!"
echo ""
echo "Frontend: http://localhost:3000"
echo "Backend:  http://localhost:8000"
echo "Agent:    ws://localhost:8001"
echo ""
echo "PIDs: Backend=$BACKEND_PID, Frontend=$FRONTEND_PID, Agent=$AGENT_PID"
echo ""
echo "Opening browser..."
sleep 2

# Open browser (cross-platform)
if [[ "$OSTYPE" == "darwin"* ]]; then
    open http://localhost:3000
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    xdg-open http://localhost:3000
fi

echo "Press Ctrl+C to stop all services..."

# Wait and handle shutdown
trap "echo 'Stopping services...'; kill $BACKEND_PID $FRONTEND_PID $AGENT_PID 2>/dev/null; exit" INT TERM
wait