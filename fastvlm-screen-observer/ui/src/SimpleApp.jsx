import { useState, useEffect, useRef } from 'react'
import './App.css'

const API_BASE = 'http://localhost:8000'

function App() {
  const [isRecording, setIsRecording] = useState(false)
  const [isConnected, setIsConnected] = useState(false)
  const [logs, setLogs] = useState([])
  const wsRef = useRef(null)
  
  // Store references at module level
  let stream = null
  let intervalId = null

  useEffect(() => {
    // Connect to WebSocket
    connectWebSocket()
    
    // Fetch initial logs
    fetchLogs()
    
    return () => {
      if (wsRef.current) {
        wsRef.current.close()
      }
      stopCapture()
    }
  }, [])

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
          setLogs(prev => [data.data, ...prev])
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

  const fetchLogs = async () => {
    try {
      const response = await fetch(`${API_BASE}/logs.json`)
      if (response.ok) {
        const data = await response.json()
        setLogs(data.reverse())
      }
    } catch (error) {
      console.error('Failed to fetch logs:', error)
    }
  }

  const startCapture = async () => {
    try {
      // Get the video element directly from DOM
      const video = document.getElementById('preview-video')
      if (!video) {
        console.error('Video element not found')
        return
      }
      
      // Request screen capture
      stream = await navigator.mediaDevices.getDisplayMedia({
        video: true,
        audio: false
      })
      
      // Set video source
      video.srcObject = stream
      setIsRecording(true)
      
      // Create canvas for capture
      const canvas = document.createElement('canvas')
      const ctx = canvas.getContext('2d')
      
      // Start capturing frames every 2 seconds
      intervalId = setInterval(() => {
        if (video.readyState === video.HAVE_ENOUGH_DATA) {
          canvas.width = video.videoWidth
          canvas.height = video.videoHeight
          ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
          
          canvas.toBlob(async (blob) => {
            if (blob) {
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
                  // Add to logs
                  setLogs(prev => {
                    if (!prev.find(log => log.frame_id === result.frame_id)) {
                      return [result, ...prev]
                    }
                    return prev
                  })
                }
              } catch (err) {
                console.error('Error sending frame:', err)
              }
            }
          }, 'image/jpeg', 0.8)
        }
      }, 2000)
      
      // Handle stream end
      stream.getVideoTracks()[0].addEventListener('ended', () => {
        stopCapture()
      })
      
    } catch (error) {
      console.error('Error starting capture:', error)
      alert('Failed to start screen sharing: ' + error.message)
      setIsRecording(false)
    }
  }

  const stopCapture = () => {
    if (stream) {
      stream.getTracks().forEach(track => track.stop())
      stream = null
    }
    
    if (intervalId) {
      clearInterval(intervalId)
      intervalId = null
    }
    
    const video = document.getElementById('preview-video')
    if (video) {
      video.srcObject = null
    }
    
    setIsRecording(false)
  }

  const clearLogs = () => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ command: 'clear_logs' }))
    }
    setLogs([])
  }

  const exportLogs = async (format) => {
    try {
      const response = await fetch(`${API_BASE}/logs.${format}`)
      if (response.ok) {
        const blob = await response.blob()
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `screen-observer-logs.${format}`
        a.click()
        URL.revokeObjectURL(url)
      }
    } catch (error) {
      console.error('Failed to export logs:', error)
    }
  }

  const formatTimestamp = (ts) => {
    return new Date(ts).toLocaleTimeString()
  }

  const stats = {
    total: logs.length,
    risks: logs.filter(log => log.risk_flags && log.risk_flags.length > 0).length,
    apps: new Set(logs.flatMap(log => log.ui_elements || [])).size
  }

  return (
    <div className="app">
      <header className="header">
        <h1>FastVLM Screen Observer</h1>
        <p>Privacy-focused local screen analysis with Apple's FastVLM-7B</p>
      </header>

      <div className="controls">
        <div className="controls-row">
          {!isRecording ? (
            <button className="btn btn-primary" onClick={startCapture}>
              <span>▶</span> Start Screen Sharing
            </button>
          ) : (
            <button className="btn btn-danger" onClick={stopCapture}>
              <span>■</span> Stop Screen Sharing
            </button>
          )}
          
          <button 
            className="btn btn-secondary" 
            onClick={clearLogs}
            disabled={logs.length === 0}
          >
            Clear Logs
          </button>
          
          <div className="status">
            <span className={`status-dot ${isConnected ? 'active' : 'inactive'}`}></span>
            {isConnected ? 'Connected to Backend' : 'Connecting...'}
          </div>
        </div>
        
        <div className="stats-row">
          <div className="stat">
            <span className="stat-label">Total Logs</span>
            <span className="stat-value">{stats.total}</span>
          </div>
          <div className="stat">
            <span className="stat-label">Risk Flags</span>
            <span className="stat-value">{stats.risks}</span>
          </div>
          <div className="stat">
            <span className="stat-label">Apps Detected</span>
            <span className="stat-value">{stats.apps}</span>
          </div>
        </div>
      </div>

      <div className="main-content">
        <div className="preview-section">
          <div className="section-header">
            <h2 className="section-title">Screen Preview</h2>
          </div>
          <div className="preview-container">
            {isRecording ? (
              <>
                <video 
                  id="preview-video"
                  className="preview-video" 
                  autoPlay 
                  muted
                />
                <div className="recording-indicator">
                  <span className="recording-dot"></span>
                  Recording
                </div>
              </>
            ) : (
              <div className="preview-placeholder">
                Click "Start Screen Sharing" to begin
              </div>
            )}
          </div>
        </div>

        <div className="logs-section">
          <div className="section-header">
            <h2 className="section-title">Analysis Logs</h2>
            <div className="export-buttons">
              <button 
                className="btn btn-small btn-secondary"
                onClick={() => exportLogs('json')}
                disabled={logs.length === 0}
              >
                JSON
              </button>
              <button 
                className="btn btn-small btn-secondary"
                onClick={() => exportLogs('csv')}
                disabled={logs.length === 0}
              >
                CSV
              </button>
              <button 
                className="btn btn-small btn-secondary"
                onClick={() => exportLogs('zip')}
                disabled={logs.length === 0}
              >
                ZIP
              </button>
            </div>
          </div>
          
          {logs.length > 0 ? (
            <div className="logs-table">
              <table>
                <thead>
                  <tr>
                    <th>Time</th>
                    <th>Summary</th>
                    <th>UI Elements</th>
                    <th>Text Snippets</th>
                    <th>Risk Flags</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map((log, index) => (
                    <tr key={log.frame_id || index}>
                      <td className="timestamp">{formatTimestamp(log.ts)}</td>
                      <td>{log.summary}</td>
                      <td>
                        <div className="ui-elements">
                          {(log.ui_elements || []).map((elem, i) => (
                            <span key={i} className="tag tag-ui">{elem}</span>
                          ))}
                        </div>
                      </td>
                      <td>{(log.text_snippets || []).join(', ')}</td>
                      <td>
                        <div className="risk-flags">
                          {(log.risk_flags || []).map((flag, i) => (
                            <span key={i} className="tag tag-risk">{flag}</span>
                          ))}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="empty-state">
              No logs yet. Start screen sharing to begin analysis.
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default App