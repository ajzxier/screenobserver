import { WebSocketServer } from 'ws';
import open from 'open';
import { runDemo } from './demo_script.js';

const PORT = 8001;

// WebSocket server for receiving commands
const wss = new WebSocketServer({ port: PORT, host: '127.0.0.1' });

console.log(`OS Automation Agent started on ws://127.0.0.1:${PORT}`);

// Store connected clients
const clients = new Set();

wss.on('connection', (ws) => {
  console.log('New client connected');
  clients.add(ws);
  
  // Send initial status
  ws.send(JSON.stringify({
    type: 'status',
    data: {
      agent: 'ready',
      platform: process.platform,
      capabilities: ['keyboard', 'mouse', 'screen', 'window']
    }
  }));
  
  ws.on('message', async (message) => {
    try {
      const data = JSON.parse(message.toString());
      console.log('Received command:', data.command);
      
      switch (data.command) {
        case 'runDemo':
          await handleRunDemo(ws);
          break;
          
        case 'focusApp':
          await handleFocusApp(ws, data.params);
          break;
          
        case 'type':
          await handleType(ws, data.params);
          break;
          
        case 'keyPress':
          await handleKeyPress(ws, data.params);
          break;
          
        case 'click':
          await handleClick(ws, data.params);
          break;
          
        case 'getScreenSize':
          await handleGetScreenSize(ws);
          break;
          
        case 'ping':
          ws.send(JSON.stringify({ type: 'pong', timestamp: Date.now() }));
          break;
          
        default:
          ws.send(JSON.stringify({
            type: 'error',
            message: `Unknown command: ${data.command}`
          }));
      }
    } catch (error) {
      console.error('Error processing message:', error);
      ws.send(JSON.stringify({
        type: 'error',
        message: error.message
      }));
    }
  });
  
  ws.on('close', () => {
    console.log('Client disconnected');
    clients.delete(ws);
  });
  
  ws.on('error', (error) => {
    console.error('WebSocket error:', error);
    clients.delete(ws);
  });
});

// Command handlers
async function handleRunDemo(ws) {
  try {
    ws.send(JSON.stringify({
      type: 'demo_started',
      message: 'Running navigation demo...'
    }));
    
    const result = await runDemo();
    
    ws.send(JSON.stringify({
      type: 'demo_completed',
      data: result
    }));
  } catch (error) {
    ws.send(JSON.stringify({
      type: 'demo_error',
      message: error.message
    }));
  }
}

async function handleFocusApp(ws, params) {
  try {
    const { appName } = params;
    
    // Use open library to launch/focus app
    await open.openApp(appName);
    
    ws.send(JSON.stringify({
      type: 'app_focused',
      data: { appName }
    }));
  } catch (error) {
    ws.send(JSON.stringify({
      type: 'focus_error',
      message: error.message
    }));
  }
}

async function handleType(ws, params) {
  try {
    const { text } = params;
    // Simplified - just acknowledge since we can't type without robotjs
    console.log('Would type:', text);
    
    ws.send(JSON.stringify({
      type: 'text_typed',
      data: { text, note: 'Simulated - install robotjs for actual typing' }
    }));
  } catch (error) {
    ws.send(JSON.stringify({
      type: 'type_error',
      message: error.message
    }));
  }
}

async function handleKeyPress(ws, params) {
  try {
    const { key } = params;
    // Simplified - just acknowledge
    console.log('Would press key:', key);
    
    ws.send(JSON.stringify({
      type: 'key_pressed',
      data: { key, note: 'Simulated' }
    }));
  } catch (error) {
    ws.send(JSON.stringify({
      type: 'keypress_error',
      message: error.message
    }));
  }
}

async function handleClick(ws, params) {
  try {
    const { x, y, button = 'left' } = params;
    // Simplified - just acknowledge
    console.log('Would click at:', x, y, 'with', button, 'button');
    
    ws.send(JSON.stringify({
      type: 'mouse_clicked',
      data: { x, y, button, note: 'Simulated' }
    }));
  } catch (error) {
    ws.send(JSON.stringify({
      type: 'click_error',
      message: error.message
    }));
  }
}

async function handleGetScreenSize(ws) {
  try {
    // Return default screen size
    ws.send(JSON.stringify({
      type: 'screen_size',
      data: {
        width: 1920,
        height: 1080,
        note: 'Default size - install robotjs for actual screen size'
      }
    }));
  } catch (error) {
    ws.send(JSON.stringify({
      type: 'screen_error',
      message: error.message
    }));
  }
}

// Broadcast to all connected clients
function broadcast(message) {
  const messageStr = typeof message === 'string' ? message : JSON.stringify(message);
  clients.forEach(client => {
    if (client.readyState === 1) { // WebSocket.OPEN
      client.send(messageStr);
    }
  });
}

// Handle process termination
process.on('SIGINT', () => {
  console.log('\nShutting down OS Automation Agent...');
  wss.close(() => {
    process.exit(0);
  });
});

// Connect to backend WebSocket
import WebSocket from 'ws';

function connectToBackend() {
  const backendWs = new WebSocket('ws://localhost:8000/control');
  
  backendWs.on('open', () => {
    console.log('Connected to backend');
  });
  
  backendWs.on('message', async (data) => {
    try {
      const message = JSON.parse(data.toString());
      
      if (message.type === 'demo_request') {
        // Backend requested demo
        console.log('Received demo request from backend');
        const result = await runDemo();
        
        // Send completion message to backend
        backendWs.send(JSON.stringify({
          command: 'broadcast',
          message: {
            type: 'demo_complete',
            data: {
              success: result.success,
              message: 'Navigation demo completed. Focus returning to app.',
              result: result
            }
          }
        }));
      }
    } catch (error) {
      console.error('Backend message error:', error);
      backendWs.send(JSON.stringify({
        command: 'broadcast',
        message: {
          type: 'demo_error',
          data: {
            message: error.message
          }
        }
      }));
    }
  });
  
  backendWs.on('close', () => {
    console.log('Disconnected from backend, reconnecting...');
    setTimeout(connectToBackend, 3000);
  });
  
  backendWs.on('error', (error) => {
    console.error('Backend connection error:', error);
  });
}

// Connect to backend after a short delay
setTimeout(connectToBackend, 2000);