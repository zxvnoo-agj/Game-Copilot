import { register, unregister, isRegistered } from '@tauri-apps/api/globalShortcut'
import { listen } from '@tauri-apps/api/event'

export type HotkeyCallback = () => void

class HotkeyService {
  private registeredHotkey: string | null = null
  private isRegistered: boolean = false
  private callbacks: Set<HotkeyCallback> = new Set()
  private unregisterFn: (() => void) | null = null

  /**
   * Register a global hotkey
   * @param hotkey The hotkey combination (e.g., "Ctrl+Shift+K")
   * @param callback Function to call when hotkey is pressed
   * @returns Promise that resolves when registration is complete
   */
  async registerHotkey(hotkey: string, callback: HotkeyCallback): Promise<void> {
    if (this.isRegistered) {
      console.warn(`Hotkey already registered: ${this.registeredHotkey}`)
      return
    }

    try {
      // Register with Tauri's global shortcut plugin
      await register(hotkey, () => {
        console.log(`Global hotkey pressed: ${hotkey}`)
        this.notifyCallbacks()
      })

      this.registeredHotkey = hotkey
      this.isRegistered = true
      this.callbacks.add(callback)

      console.log(`Global hotkey registered: ${hotkey}`)
    } catch (error) {
      console.error(`Failed to register hotkey ${hotkey}:`, error)
      throw new Error(`Failed to register hotkey: ${error}`)
    }
  }

  /**
   * Unregister the current hotkey
   */
  async unregisterHotkey(): Promise<void> {
    if (!this.isRegistered || !this.registeredHotkey) {
      return
    }

    try {
      await unregister(this.registeredHotkey)
      this.isRegistered = false
      this.registeredHotkey = null
      this.callbacks.clear()

      console.log('Global hotkey unregistered')
    } catch (error) {
      console.error('Failed to unregister hotkey:', error)
    }
  }

  /**
   * Add a callback to be invoked when the hotkey is pressed
   */
  addCallback(callback: HotkeyCallback): () => void {
    this.callbacks.add(callback)
    
    return () => {
      this.callbacks.delete(callback)
    }
  }

  /**
   * Remove a callback
   */
  removeCallback(callback: HotkeyCallback): void {
    this.callbacks.delete(callback)
  }

  /**
   * Get the currently registered hotkey
   */
  getRegisteredHotkey(): string | null {
    return this.registeredHotkey
  }

  /**
   * Check if a hotkey is currently registered
   */
  isHotkeyRegistered(): boolean {
    return this.isRegistered
  }

  private notifyCallbacks(): void {
    this.callbacks.forEach(callback => {
      try {
        callback()
      } catch (error) {
        console.error('Error in hotkey callback:', error)
      }
    })
  }
}

export const hotkeyService = new HotkeyService()
