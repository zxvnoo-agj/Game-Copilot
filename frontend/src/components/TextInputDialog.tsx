import { useState, useRef, useEffect } from 'react'

interface TextInputDialogProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (text: string) => void
  position?: { x: number; y: number }
}

export default function TextInputDialog({ isOpen, onClose, onSubmit, position }: TextInputDialogProps) {
  const [text, setText] = useState('')
  const inputRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    if (isOpen && inputRef.current) {
      inputRef.current.focus()
    }
  }, [isOpen])

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose()
      }
    }

    if (isOpen) {
      document.addEventListener('keydown', handleKeyDown)
    }

    return () => {
      document.removeEventListener('keydown', handleKeyDown)
    }
  }, [isOpen, onClose])

  const handleSubmit = () => {
    if (text.trim()) {
      onSubmit(text.trim())
      setText('')
      onClose()
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  if (!isOpen) {
    return null
  }

  const dialogStyle: React.CSSProperties = {
    position: 'fixed',
    left: position?.x ?? 20,
    bottom: position?.y ?? 100,
    width: '320px',
    backgroundColor: 'rgba(30, 30, 30, 0.95)',
    borderRadius: '12px',
    boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4)',
    padding: '12px',
    zIndex: 9998,
    backdropFilter: 'blur(10px)',
    border: '1px solid rgba(255, 255, 255, 0.1)',
  }

  return (
    <div style={dialogStyle}>
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '8px',
      }}>
        <span style={{
          fontSize: '12px',
          color: 'rgba(255, 255, 255, 0.6)',
          fontWeight: 500,
        }}>
          Text Input Mode
        </span>
        <button
          onClick={onClose}
          style={{
            background: 'none',
            border: 'none',
            color: 'rgba(255, 255, 255, 0.6)',
            cursor: 'pointer',
            padding: '4px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
          title="Close"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M18 6L6 18M6 6l12 12" />
          </svg>
        </button>
      </div>
      
      <textarea
        ref={inputRef}
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Type your message..."
        style={{
          width: '100%',
          minHeight: '60px',
          maxHeight: '120px',
          padding: '10px',
          backgroundColor: 'rgba(255, 255, 255, 0.1)',
          border: '1px solid rgba(255, 255, 255, 0.2)',
          borderRadius: '8px',
          color: 'white',
          fontSize: '14px',
          resize: 'none',
          outline: 'none',
          fontFamily: 'inherit',
          boxSizing: 'border-box',
        }}
      />
      
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginTop: '8px',
      }}>
        <span style={{
          fontSize: '11px',
          color: 'rgba(255, 255, 255, 0.4)',
        }}>
          Press Enter to send, Shift+Enter for new line
        </span>
        <button
          onClick={handleSubmit}
          disabled={!text.trim()}
          style={{
            padding: '6px 16px',
            backgroundColor: text.trim() ? 'rgba(99, 102, 241, 0.9)' : 'rgba(99, 102, 241, 0.4)',
            color: 'white',
            border: 'none',
            borderRadius: '6px',
            fontSize: '13px',
            fontWeight: 500,
            cursor: text.trim() ? 'pointer' : 'not-allowed',
            transition: 'background-color 0.2s',
          }}
        >
          Send
        </button>
      </div>
    </div>
  )
}
