import { listen } from '@tauri-apps/api/event'
import { register } from '@tauri-apps/plugin-global-shortcut'

export type AgentState = 'idle' | 'listening' | 'processing' | 'responding' | 'error'

export type MessageType =
  | 'START_VOICE_SESSION'
  | 'STOP_VOICE_SESSION'
  | 'SEND_TEXT_MESSAGE'
  | 'VOICE_SESSION_STARTED'
  | 'VOICE_SESSION_STOPPED'
  | 'TRANSCRIPTION_UPDATE'
  | 'RESPONSE_READY'
  | 'AGENT_STATE_CHANGED'
  | 'MEMORY_RETRIEVING'
  | 'MEMORY_RETRIEVED'
  | 'GUIDE_SEARCH'
  | 'GUIDE_SEARCH_RESULTS'
  | 'LAUNCH_GAME'
  | 'LAUNCH_PROGRESS'
  | 'AUTH_REQUIRED'
  | 'AUTH_STATUS'
  | 'AUTH_SUCCESS'
  | 'AUTH_ERROR'
  | 'CANCEL_AUTH'
  | 'ERROR'
  | 'ACK'

export interface WebSocketMessage {
  type: MessageType
  payload?: Record<string, unknown>
  timestamp?: number
  correlation_id?: string
}

export interface AgentStateMessage {
  state: AgentState
  metadata?: Record<string, unknown>
  timestamp: number
}

class WebSocketService {
  private ws: WebSocket | null = null
  private url: string = 'ws://localhost:8080/ws/agent'
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 1000
  private messageQueue: WebSocketMessage[] = []
  private listeners: Map<MessageType, Array<(payload: unknown) => void>> = new Map()
  private currentState: AgentState = 'idle'
  private connectionPromise: Promise<void> | null = null
  private manuallyDisconnected = false

  async connect(): Promise<void> {
    if (this.connectionPromise) {
      return this.connectionPromise
    }

    this.manuallyDisconnected = false

    this.connectionPromise = new Promise((resolve, reject) => {
      try {
        this.ws = new WebSocket(this.url)

        this.ws.onopen = () => {
          console.log('WebSocket connected')
          this.reconnectAttempts = 0
          this.flushMessageQueue()
          resolve()
        }

        this.ws.onclose = (event) => {
          console.log('WebSocket closed:', event.code, event.reason)
          this.ws = null
          this.currentState = 'idle'
          this.emit('AGENT_STATE_CHANGED', { state: 'idle', timestamp: Date.now() })
          
          if (!this.manuallyDisconnected && this.reconnectAttempts < this.maxReconnectAttempts) {
            this.scheduleReconnect()
          }
        }

        this.ws.onerror = (error) => {
          console.error('WebSocket error:', error)
          reject(error)
        }

        this.ws.onmessage = (event) => {
          try {
            const message: WebSocketMessage = JSON.parse(event.data)
            this.handleMessage(message)
          } catch (error) {
            console.error('Failed to parse message:', error)
          }
        }
      } catch (error) {
        reject(error)
      }
    })

    return this.connectionPromise
  }

  private scheduleReconnect(): void {
    this.reconnectAttempts++
    const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1)
    
    console.log(`Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts})`)
    
    this.connectionPromise = null
    
    setTimeout(() => {
      if (!this.manuallyDisconnected) {
        this.connect().catch(console.error)
      }
    }, delay)
  }

  private handleMessage(message: WebSocketMessage): void {
    console.log('Received message:', message.type)
    
    if (message.type === 'AGENT_STATE_CHANGED' && message.payload) {
      const payload = message.payload as AgentStateMessage
      this.currentState = payload.state
    }
    
    this.emit(message.type, message.payload)
  }

  private emit(type: MessageType, payload?: unknown): void {
    const listeners = this.listeners.get(type) || []
    listeners.forEach(listener => listener(payload))
  }

  on(type: MessageType, callback: (payload: unknown) => void): () => void {
    if (!this.listeners.has(type)) {
      this.listeners.set(type, [])
    }
    this.listeners.get(type)!.push(callback)
    
    return () => {
      const index = this.listeners.get(type)?.indexOf(callback)
      if (index !== undefined && index > -1) {
        this.listeners.get(type)!.splice(index, 1)
      }
    }
  }

  send(message: WebSocketMessage): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message))
    } else if (this.ws && this.ws.readyState === WebSocket.CONNECTING) {
      console.log('WebSocket connecting, queueing message')
      this.messageQueue.push(message)
    } else {
      console.warn('WebSocket not connected, attempting to reconnect')
      this.messageQueue.push(message)
      this.connectionPromise = null
      this.connect().catch(console.error)
    }
  }

  private flushMessageQueue(): void {
    while (this.messageQueue.length > 0 && this.ws?.readyState === WebSocket.OPEN) {
      const message = this.messageQueue.shift()!
      this.ws.send(JSON.stringify(message))
    }
  }

  async startVoiceSession(): Promise<void> {
    this.send({ type: 'START_VOICE_SESSION', timestamp: Date.now() })
  }

  async stopVoiceSession(audioBase64?: string): Promise<void> {
    this.send({ 
      type: 'STOP_VOICE_SESSION', 
      payload: audioBase64 ? { audio_data: audioBase64 } : undefined,
      timestamp: Date.now() 
    })
  }

  async guideSearch(query: string, sources?: string[]): Promise<void> {
    this.send({ 
      type: 'GUIDE_SEARCH', 
      payload: { query, sources },
      timestamp: Date.now() 
    })
  }

  async requestAuthStatus(): Promise<void> {
    this.send({ 
      type: 'AUTH_STATUS', 
      payload: {},
      timestamp: Date.now() 
    })
  }

  async cancelAuth(): Promise<void> {
    this.send({ 
      type: 'CANCEL_AUTH', 
      payload: {},
      timestamp: Date.now() 
    })
  }

  async launchGame(chainId: string): Promise<void> {
    this.send({ 
      type: 'LAUNCH_GAME', 
      payload: { chainId },
      timestamp: Date.now() 
    })
  }

  getState(): AgentState {
    return this.currentState
  }

  isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN
  }

  disconnect(): void {
    this.manuallyDisconnected = true
    if (this.ws) {
      this.ws.close()
      this.ws = null
      this.connectionPromise = null
    }
  }
}

export const websocketService = new WebSocketService()
