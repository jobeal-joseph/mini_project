import { useState, useCallback, useEffect } from 'react'
import { LiveKitRoom, BarVisualizer, useVoiceAssistant, useRoomContext, RoomAudioRenderer } from '@livekit/components-react'
import { RoomEvent } from 'livekit-client'
import { useAuth } from '../context/AuthContext'
import './VoiceWidget.css'

const ROOM_NAME = 'hotel-voice'

function TranscriptionDisplay() {
  const room = useRoomContext();
  const [messages, setMessages] = useState([]);

  useEffect(() => {
    if (!room) return;
    
    const handleTranscription = (segments, participant) => {
      setMessages(prev => {
        let newMsgs = [...prev];
        const isAgent = participant?.isAgent;
        const name = isAgent ? 'AI' : 'You';
        
        segments.forEach(segment => {
          const msgId = segment.id;
          const existingIdx = newMsgs.findIndex(m => m.id === msgId);
          if (existingIdx !== -1) {
            newMsgs[existingIdx] = { ...newMsgs[existingIdx], text: segment.text, final: segment.final };
          } else {
            newMsgs.push({ id: msgId, text: segment.text, name, final: segment.final, isAgent });
          }
        });
        
        return newMsgs.slice(-5); // keep last 5 messages
      });
    };
    
    room.on(RoomEvent.TranscriptionReceived, handleTranscription);
    return () => room.off(RoomEvent.TranscriptionReceived, handleTranscription);
  }, [room]);

  return (
    <div className="transcription-container">
      {messages.length === 0 && <div className="transcription-empty">Listening...</div>}
      {messages.map((m, i) => (
        <div key={m.id || i} className={`transcript-msg ${m.isAgent ? 'msg-ai' : 'msg-user'}`}>
          <span className="msg-name">{m.name}:</span> {m.text}
        </div>
      ))}
    </div>
  )
}

function ActiveAgentUI() {
  const { state, audioTrack } = useVoiceAssistant();
  
  return (
    <div className="active-agent-ui">
      <div className="visualizer-container">
        <BarVisualizer state={state} barCount={5} trackRef={audioTrack} />
      </div>
      <TranscriptionDisplay />
      <RoomAudioRenderer />
    </div>
  )
}

export default function VoiceWidget() {
  const { getLiveKitToken, isAuthenticated } = useAuth()
  const [token, setToken] = useState(null)
  const [url, setUrl] = useState(null)
  const [error, setError] = useState('')
  const [connecting, setConnecting] = useState(false)
  const [isOpen, setIsOpen] = useState(false)

  const connect = useCallback(async () => {
    if (!isAuthenticated) {
      setError('Please sign in first.')
      return
    }
    setError('')
    setConnecting(true)
    try {
      const data = await getLiveKitToken(ROOM_NAME)
      setToken(data.token)
      setUrl(data.url)
      setIsOpen(true)
    } catch (err) {
      setError(err.message || 'Failed to connect')
    } finally {
      setConnecting(false)
    }
  }, [isAuthenticated, getLiveKitToken])

  const disconnect = () => {
    setToken(null)
    setUrl(null)
    setIsOpen(false)
  }

  const toggleOpen = () => {
    if (token) {
      setIsOpen(!isOpen)
    } else {
      setIsOpen(!isOpen)
    }
  }

  return (
    <div className={`voice-widget-container ${isOpen ? 'open' : ''}`}>
      <button className={`voice-fab ${token ? 'is-active' : ''}`} onClick={toggleOpen} aria-label="Toggle Voice Assistant">
        {token && isOpen ? (
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
        ) : (
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z"></path><path d="M19 10v2a7 7 0 0 1-14 0v-2"></path><line x1="12" y1="19" x2="12" y2="23"></line><line x1="8" y1="23" x2="16" y2="23"></line></svg>
        )}
      </button>

      {isOpen && (
        <div className="voice-panel">
          <div className="voice-panel-header">
            <h3>AI Concierge</h3>
            {token && (
               <button className="disconnect-btn" onClick={disconnect}>End Call</button>
            )}
          </div>
          <div className="voice-panel-content">
            {error && <div className="voice-error">{error}</div>}
            
            {!token || !url ? (
               <div className="voice-connect-prompt">
                 <p>Need help? Speak naturally to book a room or check availability.</p>
                 <button 
                   className="widget-connect-btn"
                   onClick={connect}
                   disabled={connecting || !isAuthenticated}
                 >
                   {connecting ? 'Connecting...' : isAuthenticated ? 'Start Chat' : 'Sign in to start'}
                 </button>
               </div>
            ) : (
               <div className="voice-room-active">
                 <LiveKitRoom
                    serverUrl={url}
                    token={token}
                    connect={true}
                    audio={true}
                    video={false}
                 >
                    <ActiveAgentUI />
                 </LiveKitRoom>
               </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
