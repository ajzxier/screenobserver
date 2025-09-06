# FastVLM-7B Screen Observer

A privacy-focused, local-only screen analysis tool using Apple's FastVLM-7B model for real-time content understanding and OS automation.

## Features

- **Real-time Screen Analysis**: Captures and analyzes screen content at 0.5-2fps using FastVLM-7B
- **Content Understanding**: Extracts UI elements, text snippets, and identifies risk flags (PII, financial data)
- **OS Automation**: Demonstrates local automation capabilities with browser navigation
- **Privacy-First**: All processing happens locally - no data leaves your machine
- **Comprehensive Logging**: Export analysis results as JSON, CSV, or ZIP with thumbnails

## Architecture

- **Frontend**: React/Vite app on localhost:3000
- **Backend**: Python FastAPI server with FastVLM-7B on localhost:8000
- **Agent**: Node.js OS automation service with @nut-tree/nut-js

## Requirements

- Python 3.9+
- Node.js 18+
- 16GB+ RAM recommended
- Apple Silicon Mac (for optimal Metal/MPS acceleration) or CUDA-capable GPU

## Quick Start

1. Install backend dependencies:
```bash
cd server
pip install -r requirements.txt
```

2. Install frontend dependencies:
```bash
cd ui
npm install
```

3. Install agent dependencies:
```bash
cd agent
npm install
```

4. Start all services:
```bash
# Terminal 1 - Backend
cd server && python main.py

# Terminal 2 - Frontend
cd ui && npm run dev

# Terminal 3 - Agent
cd agent && node index.js
```

5. Open http://localhost:3000 in your browser

## Usage

1. Click "Start Screen Sharing" and select a screen/window to share
2. The system will analyze frames in real-time and display results
3. Use "Run Navigation Demo" to see OS automation in action
4. Export logs anytime via JSON/CSV/ZIP buttons

## Privacy & Security

- All services bound to 127.0.0.1 (localhost only)
- Explicit user consent required for screen sharing
- Frames are analyzed but not stored by default
- Clear visual indicators when recording

## License

This project uses Apple's FastVLM-7B model. Please refer to the model's license terms for usage restrictions.