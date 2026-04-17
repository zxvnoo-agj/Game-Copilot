import { useState, useCallback, useEffect } from 'react'

export type PetState = 'idle' | 'listening' | 'processing' | 'responding' | 'error'

export interface PetStateData {
  state: PetState
  message: string
  opacity: number
  isVisible: boolean
  lastUpdated: number
}

type StateChangeCallback = (state: PetStateData) => void

class PetStateManager {
  private state: PetStateData = {
    state: 'idle',
    message: '',
    opacity: 0.8,
    isVisible: true,
    lastUpdated: Date.now()
  }
  
  private listeners: Set<StateChangeCallback> = new Set()

  subscribe(callback: StateChangeCallback): () => void {
    this.listeners.add(callback)
    callback(this.state)
    
    return () => {
      this.listeners.delete(callback)
    }
  }

  private notifyListeners(): void {
    this.listeners.forEach(callback => {
      try {
        callback(this.state)
      } catch (error) {
        console.error('Error in state listener:', error)
      }
    })
  }

  private updateState(updates: Partial<PetStateData>): void {
    this.state = {
      ...this.state,
      ...updates,
      lastUpdated: Date.now()
    }
    this.notifyListeners()
  }

  setState(state: PetState, message: string = ''): void {
    this.updateState({ state, message })
  }

  startListening(): void {
    this.setState('listening', 'Listening...')
  }

  startProcessing(): void {
    this.setState('processing', 'Thinking...')
  }

  startResponding(response: string): void {
    this.setState('responding', response)
  }

  setError(errorMessage: string): void {
    this.setState('error', errorMessage)
  }

  setIdle(): void {
    this.setState('idle', '')
  }

  setOpacity(opacity: number): void {
    const clampedOpacity = Math.max(0.0, Math.min(1.0, opacity))
    this.updateState({ opacity: clampedOpacity })
  }

  show(): void {
    this.updateState({ isVisible: true })
  }

  hide(): void {
    this.updateState({ isVisible: false })
  }

  toggleVisibility(): void {
    this.updateState({ isVisible: !this.state.isVisible })
  }

  getCurrentState(): PetStateData {
    return { ...this.state }
  }

  setMessage(message: string): void {
    this.updateState({ message })
  }

  getStateColor(): string {
    switch (this.state.state) {
      case 'idle': return '#4ade80'
      case 'listening': return '#facc15'
      case 'processing': return '#60a5fa'
      case 'responding': return '#a78bfa'
      case 'error': return '#ef4444'
      default: return '#4ade80'
    }
  }

  isActive(): boolean {
    return ['listening', 'processing', 'responding'].includes(this.state.state)
  }
}

const petStateManager = new PetStateManager()
export { petStateManager }

export function usePetState() {
  const [state, setState] = useState<PetStateData>(petStateManager.getCurrentState())
  
  useEffect(() => {
    return petStateManager.subscribe(setState)
  }, [])

  return {
    state: state.state,
    message: state.message,
    opacity: state.opacity,
    isVisible: state.isVisible,
    fullState: state,
    setPetState: useCallback((s: PetState, m?: string) => petStateManager.setState(s, m), []),
    startListening: useCallback(() => petStateManager.startListening(), []),
    startProcessing: useCallback(() => petStateManager.startProcessing(), []),
    startResponding: useCallback((r: string) => petStateManager.startResponding(r), []),
    setError: useCallback((e: string) => petStateManager.setError(e), []),
    setIdle: useCallback(() => petStateManager.setIdle(), []),
    setOpacity: useCallback((o: number) => petStateManager.setOpacity(o), []),
    show: useCallback(() => petStateManager.show(), []),
    hide: useCallback(() => petStateManager.hide(), []),
    toggleVisibility: useCallback(() => petStateManager.toggleVisibility(), []),
    setMessage: useCallback((m: string) => petStateManager.setMessage(m), []),
    getStateColor: () => petStateManager.getStateColor(),
    isActive: () => petStateManager.isActive()
  }
}