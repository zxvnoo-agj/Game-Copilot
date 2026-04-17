import { useState, useEffect, useCallback, useRef } from 'react'
import { websocketService, AgentState } from './services/websocket'
import { hotkeyService } from './services/hotkey_service'
import { audioService } from './services/audio_service'
import { petStateManager } from './services/pet_state_service'
import Pet from './components/Pet'
import Overlay from './components/Overlay'
import SettingsDialog from './components/SettingsDialog'
import PetActionMenu from './components/PetActionMenu'
import TextInputDialog from './components/TextInputDialog'
import SearchResults, { SearchResultsData } from './components/SearchResults'
import './App.css'

interface Settings {
  llm_provider: string
  llm_api_key: string
  llm_model: string
  input_mode?: 'voice' | 'text'
}

function App() {
  const [agentState, setAgentState] = useState<AgentState>('idle')
  const [connected, setConnected] = useState(false)
  const [displayText, setDisplayText] = useState('')
  const [isSettingsOpen, setIsSettingsOpen] = useState(false)
  const [settings, setSettings] = useState<Settings | null>(null)
  const [isMenuOpen, setIsMenuOpen] = useState(false)
  const [menuPosition, setMenuPosition] = useState<{ x: number; y: number } | undefined>(undefined)
  const [isRecallingMemory, setIsRecallingMemory] = useState(false)
  const [inputMode, setInputMode] = useState<'voice' | 'text'>('voice')
  const [isTextInputOpen, setIsTextInputOpen] = useState(false)
  const [searchData, setSearchData] = useState<SearchResultsData | null>(null)
  const audioChunksRef = useRef<ArrayBuffer[]>([])

  const connectWebSocket = useCallback(async () => {
    try {
      await websocketService.connect()
      console.log('WebSocket connected successfully')
      setConnected(true)
    } catch (error) {
      console.error('WebSocket connection failed:', error)
      setConnected(false)
    }
  }, [])

  const loadSettings = useCallback(async () => {
    try {
      const response = await fetch('http://localhost:8080/api/settings')
      if (response.ok) {
        const data = await response.json()
        setSettings(data)
        if (data.input_mode) {
          setInputMode(data.input_mode)
        }
      }
    } catch (error) {
      console.error('Failed to load settings:', error)
    }
  }, [])

  // Initialize hotkey and audio on mount
  useEffect(() => {
    // Register global hotkey (Ctrl+Shift+K)
    hotkeyService.registerHotkey('CommandOrControl+Shift+K', () => {
      console.log('Global hotkey pressed!')
      handleHotkeyPressed()
    }).catch(err => {
      console.error('Failed to register hotkey:', err)
    })

    // Request microphone permission on mount
    audioService.requestPermission().then(granted => {
      if (!granted) {
        console.warn('Microphone permission not granted')
      }
    })

    return () => {
      hotkeyService.unregisterHotkey()
      audioService.dispose()
    }
  }, [])

  useEffect(() => {
    connectWebSocket()
    loadSettings()

    const unsubscribeState = websocketService.on('AGENT_STATE_CHANGED', (payload) => {
      if (payload && typeof payload === 'object' && 'state' in payload) {
        const newState = payload.state as AgentState
        setAgentState(newState)
        
        // Update pet state manager
        switch (newState) {
          case 'listening':
            petStateManager.startListening()
            break
          case 'processing':
            petStateManager.startProcessing()
            break
          case 'responding':
            break
          case 'idle':
            petStateManager.setIdle()
            break
          case 'error':
            petStateManager.setError('An error occurred')
            break
        }
      }
    })

    const unsubscribeTranscription = websocketService.on('TRANSCRIPTION_UPDATE', (payload) => {
      if (payload && typeof payload === 'object' && 'text' in payload) {
        const text = payload.text as string
        setDisplayText(text)
        petStateManager.setMessage(text)
      }
    })

    const unsubscribeResponse = websocketService.on('RESPONSE_READY', (payload) => {
      if (payload && typeof payload === 'object' && 'text' in payload) {
        const text = payload.text as string
        setDisplayText(text)
        petStateManager.startResponding(text)
      }
    })

    const unsubscribeMemoryRetrieving = websocketService.on('MEMORY_RETRIEVING', () => {
      setIsRecallingMemory(true)
    })

    const unsubscribeMemoryRetrieved = websocketService.on('MEMORY_RETRIEVED', () => {
      setIsRecallingMemory(false)
    })

    return () => {
      unsubscribeState()
      unsubscribeTranscription()
      unsubscribeResponse()
      unsubscribeMemoryRetrieving()
      unsubscribeMemoryRetrieved()
      websocketService.disconnect()
    }
  }, [connectWebSocket, loadSettings])

  // 处理搜索结果接收
  const handleSearchResultsReceived = useCallback((data: SearchResultsData) => {
    setSearchData(data)
  }, [])

  // 清除搜索结果
  const handleClearSearch = useCallback(() => {
    setSearchData(null)
  }, [])

  const handleHotkeyPressed = async () => {
    if (agentState === 'idle') {
      await startVoiceSession()
    } else if (agentState === 'listening') {
      await stopVoiceSession()
    }
  }

  const startVoiceSession = async () => {
    try {
      audioChunksRef.current = []
      
      await audioService.startCapture(
        (data) => {
          // Send audio data to backend via WebSocket
          audioChunksRef.current.push(data)
          // TODO: Stream audio data to backend
        },
        (error) => {
          console.error('Audio capture error:', error)
          petStateManager.setError('Microphone error: ' + error.message)
        }
      )
      
      setIsRecording(true)
      websocketService.startVoiceSession()
    } catch (error) {
      console.error('Failed to start voice session:', error)
      petStateManager.setError('Failed to start recording')
    }
  }

  const stopVoiceSession = async () => {
    try {
      const audioBlob = await audioService.stopCapture()
      setIsRecording(false)
      
      if (audioBlob) {
        // Convert audio blob to base64 and send to backend
        const reader = new FileReader()
        reader.onloadend = () => {
          const base64Audio = (reader.result as string).split(',')[1]
          websocketService.stopVoiceSession(base64Audio)
        }
        reader.readAsDataURL(audioBlob)
      } else {
        websocketService.stopVoiceSession()
      }
    } catch (error) {
      console.error('Failed to stop voice session:', error)
    }
  }

  const handlePetClick = () => {
    if (inputMode === 'text') {
      // In text mode, clicking pet opens text input
      setIsTextInputOpen(true)
    } else {
      // In voice mode, clicking pet starts/stops voice session
      if (agentState === 'idle') {
        startVoiceSession()
      } else if (agentState === 'listening') {
        stopVoiceSession()
      }
    }
  }

  const handlePetContextMenu = (e: React.MouseEvent) => {
    e.preventDefault()
    // Get pet element and calculate its center for radial menu
    const target = e.currentTarget as HTMLElement
    const rect = target.getBoundingClientRect()
    const centerX = rect.left + rect.width / 2
    const centerY = rect.top + rect.height / 2
    setMenuPosition({ x: centerX, y: centerY })
    setIsMenuOpen(true)
  }

  const handleCloseMenu = () => {
    setIsMenuOpen(false)
    setMenuPosition(undefined)
  }

  const handleOpenSettings = () => {
    setIsSettingsOpen(true)
  }

  const handleSaveSettings = async (newSettings: Settings) => {
    const response = await fetch('http://localhost:8080/api/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(newSettings),
    })

    if (!response.ok) {
      const error = await response.json()
      throw new Error(error.detail || 'Failed to save settings')
    }

    await loadSettings()
  }

  const handleToggleInputMode = async () => {
    const newMode = inputMode === 'voice' ? 'text' : 'voice'
    setInputMode(newMode)
    
    // Save to backend
    try {
      await fetch('http://localhost:8080/api/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...settings, input_mode: newMode }),
      })
    } catch (error) {
      console.error('Failed to save input mode:', error)
    }
    
    console.log(`Switched to ${newMode} input mode`)
  }

  const handleTextSubmit = (text: string) => {
    if (!text.trim()) return
    
    // Send text to backend for processing
    websocketService.send({
      type: 'SEND_TEXT_MESSAGE',
      payload: { text },
      timestamp: Date.now()
    })
  }

  return (
    <div className="app">
      <Pet 
        state={agentState} 
        onClick={handlePetClick} 
        onContextMenu={handlePetContextMenu}
        isRecallingMemory={isRecallingMemory}
      />
      <PetActionMenu
        state={agentState}
        isOpen={isMenuOpen}
        onClose={handleCloseMenu}
        onSettings={handleOpenSettings}
        position={menuPosition}
        inputMode={inputMode}
        onToggleInputMode={handleToggleInputMode}
      />
      <TextInputDialog
        isOpen={isTextInputOpen}
        onClose={() => setIsTextInputOpen(false)}
        onSubmit={handleTextSubmit}
        position={{ x: 20, y: 100 }}
      />
      <Overlay 
        state={agentState} 
        connected={connected}
        text={displayText}
        searchData={searchData}
        onClearSearch={handleClearSearch}
      />
      <SettingsDialog
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        onSave={handleSaveSettings}
        initialSettings={settings}
      />
      {/* SearchResults组件只负责接收WebSocket消息 */}
      <SearchResults onResultsReceived={handleSearchResultsReceived} />
    </div>
  )
}

export default App
