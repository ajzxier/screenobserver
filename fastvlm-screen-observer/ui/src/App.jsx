import { useState, useEffect, useRef } from 'react'
import './App.css'

const API_BASE = 'http://localhost:8000'

function App() {
  const [isRecording, setIsRecording] = useState(false)
  const [isConnected, setIsConnected] = useState(false)
  const [logs, setLogs] = useState([])
  const [demoStatus, setDemoStatus] = useState('') 
  const [frameRate, setFrameRate] = useState(1) // fps (0.5-2)
  const wsRef = useRef(null)
  const streamRef = useRef(null)
  const intervalRef = useRef(null)
  const videoRef = useRef(null)
  const canvasRef = useRef(null)

  useEffect(() => {
    // Connect to WebSocket
    connectWebSocket()
    
    // Load logs from localStorage
    const savedLogs = localStorage.getItem('screenObserverLogs')
    if (savedLogs) {
      try {
        setLogs(JSON.parse(savedLogs))
      } catch (e) {
        console.error('Failed to load saved logs:', e)
      }
    }
    
    return () => {
      if (wsRef.current) {
        wsRef.current.close()
      }
      stopCapture()
    }
  }, [])

  // Save logs to localStorage whenever they change
  useEffect(() => {
    if (logs.length > 0) {
      localStorage.setItem('screenObserverLogs', JSON.stringify(logs))
    }
  }, [logs])

  const connectWebSocket = () => {
    try {
      const ws = new WebSocket(`ws://localhost:8000/control`)
      
      ws.onopen = () => {
        console.log('WebSocket connected')
        setIsConnected(true)
        ws.send(JSON.stringify({ command: 'get_status' }))
      }
      
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data)
        if (data.type === 'new_log') {
          setLogs(prev => {
            const exists = prev.some(log => log.frame_id === data.data.frame_id)
            if (!exists) {
              const newLogs = [data.data, ...prev]
              // Keep only last 100 logs in memory
              return newLogs.slice(0, 100)
            }
            return prev
          })
        } else if (data.type === 'demo_complete') {
          console.log('Navigation demo completed:', data.data.message)
          setDemoStatus('completed')
          window.focus()
          setTimeout(() => setDemoStatus(''), 3000)
        } else if (data.type === 'demo_error') {
          console.error('Navigation demo error:', data.data.message)
          alert('Navigation demo error: ' + data.data.message)
          setDemoStatus('')
        } else if (data.type === 'logs_cleared') {
          localStorage.removeItem('screenObserverLogs')
        }
      }
      
      ws.onclose = () => {
        console.log('WebSocket disconnected')
        setIsConnected(false)
        setTimeout(connectWebSocket, 3000)
      }
      
      ws.onerror = (error) => {
        console.error('WebSocket error:', error)
      }
      
      wsRef.current = ws
    } catch (error) {
      console.error('Failed to connect WebSocket:', error)
      setTimeout(connectWebSocket, 3000)
    }
  }

  const startCapture = async () => {
    try {
      // Request screen capture with frameRate hint
      const stream = await navigator.mediaDevices.getDisplayMedia({
        video: { 
          frameRate: { ideal: frameRate, max: 2 },
          cursor: 'always'
        },
        audio: false
      })
      
      streamRef.current = stream
      
      // Set up video element
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        await videoRef.current.play()
      }
      
      setIsRecording(true)
      
      // Start capturing frames
      const captureInterval = 1000 / frameRate // Convert fps to ms
      startFrameCapture(captureInterval)
      
      // Handle stream end
      stream.getVideoTracks()[0].addEventListener('ended', () => {
        stopCapture()
      })
      
    } catch (error) {
      console.error('Error starting capture:', error)
      if (error.name !== 'NotAllowedError') {
        alert('Failed to start screen sharing: ' + error.message)
      }
    }
  }

  const startFrameCapture = (interval) => {
    if (!canvasRef.current || !videoRef.current) return
    
    const canvas = canvasRef.current
    const video = videoRef.current
    const ctx = canvas.getContext('2d')
    
    intervalRef.current = setInterval(() => {
      if (!streamRef.current || !streamRef.current.active) {
        clearInterval(intervalRef.current)
        return
      }
      
      if (video.readyState === video.HAVE_ENOUGH_DATA) {
        // Set canvas size to match video
        canvas.width = video.videoWidth
        canvas.height = video.videoHeight
        
        // Draw video frame to canvas
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
        
        // Convert to blob and send
        canvas.toBlob(async (blob) => {
          if (blob && streamRef.current && streamRef.current.active) {
            const formData = new FormData()
            formData.append('file', blob, 'frame.jpg')
            
            try {
              const response = await fetch(`${API_BASE}/analyze-frame`, {
                method: 'POST',
                body: formData
              })
              
              if (response.ok) {
                const result = await response.json()
                console.log('Frame analyzed:', result.summary)
              }
            } catch (err) {
              console.error('Error sending frame:', err)
            }
          }
        }, 'image/jpeg', 0.8)
      }
    }, interval)
  }

  const stopCapture = () => {
    // Clear interval
    if (intervalRef.current) {
      clearInterval(intervalRef.current)
      intervalRef.current = null
    }
    
    // Stop stream
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop())
      streamRef.current = null
    }
    
    // Clear video
    if (videoRef.current) {
      videoRef.current.srcObject = null
    }
    
    setIsRecording(false)
  }

  const runNavigationDemo = async () => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      setDemoStatus('running')
      wsRef.current.send(JSON.stringify({ command: 'runDemo' }))
    } else {
      alert('WebSocket not connected. Please wait and try again.')
    }
  }

  const clearLogs = () => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ command: 'clear_logs' }))
    }
    setLogs([])
    localStorage.removeItem('screenObserverLogs')
  }

  const downloadLogs = (format) => {
    if (format === 'json') {
      const dataStr = JSON.stringify(logs, null, 2)
      const blob = new Blob([dataStr], { type: 'application/json' })
      downloadBlob(blob, 'logs.json')
    } else if (format === 'csv') {
      const csv = logsToCSV(logs)
      const blob = new Blob([csv], { type: 'text/csv' })
      downloadBlob(blob, 'logs.csv')
    } else if (format === 'zip') {
      // Fetch from server for ZIP with images
      fetchAndDownload(`${API_BASE}/logs.zip`, 'screen-observer-export.zip')
    }
  }

  const logsToCSV = (logs) => {
    if (logs.length === 0) return ''
    
    const headers = ['Timestamp', 'Frame ID', 'Summary', 'UI Elements', 'Text Snippets', 'Risk Flags']
    const rows = logs.map(log => [
      log.ts,
      log.frame_id,
      log.summary,
      (log.ui_elements || []).join('; '),
      (log.text_snippets || []).join('; '),
      (log.risk_flags || []).join('; ')
    ])
    
    const csvContent = [
      headers.join(','),
      ...rows.map(row => row.map(cell => `"${cell}"`).join(','))
    ].join('\n')
    
    return csvContent
  }

  const downloadBlob = (blob, filename) => {
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    URL.revokeObjectURL(url)
  }

  const fetchAndDownload = async (url, filename) => {
    try {
      const response = await fetch(url)
      if (response.ok) {
        const blob = await response.blob()
        downloadBlob(blob, filename)
      }
    } catch (error) {
      console.error('Failed to download:', error)
    }
  }

  const formatTimestamp = (ts) => {
    return new Date(ts).toLocaleTimeString()
  }

  return (
    <div className="app">
      <header className="header">
        <h1>FastVLM Screen Observer</h1>
        <p>Privacy-focused local screen analysis (0.5-2fps capture)</p>
      </header>

      <div className="controls">
        <div className="controls-row">
          <button 
            className="btn btn-primary" 
            onClick={isRecording ? stopCapture : startCapture}
          >
            {isRecording ? '■ Stop Share' : '▶ Start Share'}
          </button>
          
          <button 
            className="btn btn-secondary" 
            onClick={runNavigationDemo}
            disabled={!isConnected || demoStatus === 'running'}
          >
            {demoStatus === 'running' ? '⏳ Demo Running...' : '🚀 Run Navigation Demo'}
          </button>
          
          <div className="frame-rate-control">
            <label>FPS: </label>
            <select 
              value={frameRate} 
              onChange={(e) => setFrameRate(parseFloat(e.target.value))}
              disabled={isRecording}
            >
              <option value="0.5">0.5</option>
              <option value="1">1.0</option>
              <option value="1.5">1.5</option>
              <option value="2">2.0</option>
            </select>
          </div>
          
          <div className="status">
            <span className={`status-dot ${isConnected ? 'active' : 'inactive'}`}></span>
            {isConnected ? 'Connected' : 'Connecting...'}
          </div>
        </div>
        
        <div className="controls-row">
          <button 
            className="btn btn-secondary" 
            onClick={() => downloadLogs('json')}
            disabled={logs.length === 0}
          >
            📥 Download JSON
          </button>
          <button 
            className="btn btn-secondary" 
            onClick={() => downloadLogs('csv')}
            disabled={logs.length === 0}
          >
            📊 Download CSV
          </button>
          <button 
            className="btn btn-secondary" 
            onClick={() => downloadLogs('zip')}
            disabled={logs.length === 0}
          >
            🗜️ Download ZIP
          </button>
          <button 
            className="btn btn-danger" 
            onClick={clearLogs}
            disabled={logs.length === 0}
          >
            🗑️ Clear Logs
          </button>
        </div>
      </div>

      <div className="main-content">
        <div className="preview-section">
          <h2>Live Preview</h2>
          <div className="preview-container">
            <video 
              ref={videoRef}
              className="preview-video" 
              autoPlay 
              muted
              style={{ display: isRecording ? 'block' : 'none' }}
            />
            <canvas 
              ref={canvasRef}
              style={{ display: 'none' }}
            />
            {!isRecording && (
              <div className="preview-placeholder">
                Click "Start Share" to begin screen capture
              </div>
            )}
            {isRecording && (
              <div className="recording-indicator">
                <span className="recording-dot"></span>
                Recording at {frameRate} fps
              </div>
            )}
          </div>
        </div>

        <div className="logs-section">
          <h2>Analysis Logs ({logs.length})</h2>
          
          <div className="logs-table-container">
            {logs.length > 0 ? (
              <table className="logs-table">
                <thead>
                  <tr>
                    <th>Time</th>
                    <th>Summary</th>
                    <th>UI Elements</th>
                    <th>Text</th>
                    <th>Risks</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map((log) => (
                    <tr key={log.frame_id}>
                      <td>{formatTimestamp(log.ts)}</td>
                      <td>{log.summary}</td>
                      <td>
                        {(log.ui_elements || []).map((elem, i) => (
                          <span key={i} className="tag">{elem}</span>
                        ))}
                      </td>
                      <td>{(log.text_snippets || []).join(', ')}</td>
                      <td>
                        {(log.risk_flags || []).map((flag, i) => (
                          <span key={i} className="tag tag-risk">{flag}</span>
                        ))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="empty-state">
                No logs yet. Start screen sharing to begin analysis.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default App