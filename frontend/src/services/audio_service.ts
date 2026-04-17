import { invoke } from '@tauri-apps/api/tauri'

export interface AudioConfig {
  sampleRate: number
  channels: number
  bufferSize: number
}

export interface AudioStream {
  sampleRate: number
  channels: number
  buffer: Float32Array
}

class AudioService {
  private mediaRecorder: MediaRecorder | null = null
  private audioContext: AudioContext | null = null
  private stream: MediaStream | null = null
  private isRecording: boolean = false
  private audioChunks: Blob[] = []
  private onDataCallback: ((data: ArrayBuffer) => void) | null = null
  private onErrorCallback: ((error: Error) => void) | null = null

  private defaultConfig: AudioConfig = {
    sampleRate: 16000,
    channels: 1,
    bufferSize: 4096
  }

  /**
   * Request microphone permission and initialize audio capture
   * @returns Promise that resolves when permission is granted
   */
  async requestPermission(): Promise<boolean> {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          sampleRate: this.defaultConfig.sampleRate,
          channelCount: this.defaultConfig.channels,
          echoCancellation: true,
          noiseSuppression: true
        } 
      })
      
      // Don't store the stream yet, just check permission
      stream.getTracks().forEach(track => track.stop())
      
      console.log('Microphone permission granted')
      return true
    } catch (error) {
      console.error('Microphone permission denied:', error)
      return false
    }
  }

  /**
   * Start audio capture from microphone
   * @param onData Callback for audio data chunks
   * @param onError Callback for errors
   */
  async startCapture(
    onData: (data: ArrayBuffer) => void,
    onError: (error: Error) => void
  ): Promise<void> {
    if (this.isRecording) {
      console.warn('Audio capture already in progress')
      return
    }

    this.onDataCallback = onData
    this.onErrorCallback = onError

    try {
      // Get microphone stream
      this.stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          sampleRate: this.defaultConfig.sampleRate,
          channelCount: this.defaultConfig.channels,
          echoCancellation: true,
          noiseSuppression: true
        }
      })

      // Create audio context for processing
      this.audioContext = new AudioContext({
        sampleRate: this.defaultConfig.sampleRate
      })

      // Create media recorder
      this.mediaRecorder = new MediaRecorder(this.stream, {
        mimeType: 'audio/webm;codecs=opus'
      })

      this.audioChunks = []

      this.mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          this.audioChunks.push(event.data)
          
          // Convert blob to ArrayBuffer and send to callback
          event.data.arrayBuffer().then(buffer => {
            if (this.onDataCallback) {
              this.onDataCallback(buffer)
            }
          })
        }
      }

      this.mediaRecorder.onerror = (event) => {
        const error = new Error('MediaRecorder error: ' + event)
        console.error('MediaRecorder error:', event)
        if (this.onErrorCallback) {
          this.onErrorCallback(error)
        }
      }

      // Start recording with 100ms timeslice for streaming
      this.mediaRecorder.start(100)
      this.isRecording = true

      console.log('Audio capture started')
    } catch (error) {
      console.error('Failed to start audio capture:', error)
      if (this.onErrorCallback) {
        this.onErrorCallback(error as Error)
      }
      throw error
    }
  }

  /**
   * Stop audio capture
   * @returns The complete audio blob
   */
  async stopCapture(): Promise<Blob | null> {
    if (!this.isRecording || !this.mediaRecorder) {
      return null
    }

    return new Promise((resolve) => {
      if (!this.mediaRecorder) {
        resolve(null)
        return
      }

      this.mediaRecorder.onstop = () => {
        const audioBlob = new Blob(this.audioChunks, { type: 'audio/webm' })
        
        // Clean up
        this.cleanup()
        
        console.log('Audio capture stopped')
        resolve(audioBlob)
      }

      this.mediaRecorder.stop()
    })
  }

  /**
   * Check if currently recording
   */
  isCapturing(): boolean {
    return this.isRecording
  }

  /**
   * Get audio devices list
   */
  async getAudioDevices(): Promise<MediaDeviceInfo[]> {
    try {
      const devices = await navigator.mediaDevices.enumerateDevices()
      return devices.filter(device => device.kind === 'audioinput')
    } catch (error) {
      console.error('Failed to enumerate audio devices:', error)
      return []
    }
  }

  /**
   * Set audio input device (requires restart of capture)
   */
  async setAudioDevice(deviceId: string): Promise<void> {
    // Stop current capture if running
    if (this.isRecording) {
      await this.stopCapture()
    }

    // Note: Device selection would be implemented here
    // For now, the browser will use the default device
    console.log(`Audio device selected: ${deviceId}`)
  }

  /**
   * Clean up resources
   */
  private cleanup(): void {
    if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
      this.mediaRecorder.stop()
    }

    if (this.stream) {
      this.stream.getTracks().forEach(track => track.stop())
      this.stream = null
    }

    if (this.audioContext) {
      this.audioContext.close()
      this.audioContext = null
    }

    this.mediaRecorder = null
    this.isRecording = false
    this.audioChunks = []
    this.onDataCallback = null
    this.onErrorCallback = null
  }

  /**
   * Dispose of all resources
   */
  dispose(): void {
    this.cleanup()
  }
}

export const audioService = new AudioService()
