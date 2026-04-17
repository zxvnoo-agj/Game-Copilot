import { useEffect, useRef } from 'react'
import { AgentState } from '../services/websocket'

interface PetActionMenuProps {
  state: AgentState
  isOpen: boolean
  onClose: () => void
  onSettings: () => void
  position?: { x: number; y: number }
  inputMode: 'voice' | 'text'
  onToggleInputMode: () => void
}

interface MenuItem {
  id: string
  label: string
  angle: number
  icon: React.ReactNode
  onClick: () => void
}

export default function PetActionMenu({
  state,
  isOpen,
  onClose,
  onSettings,
  position,
  inputMode,
  onToggleInputMode,
}: PetActionMenuProps) {
  const menuRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        onClose()
      }
    }

    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside)
    }

    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
    }
  }, [isOpen, onClose])

  const handleSettings = () => {
    onClose()
    onSettings()
  }

  const handleToggleInputMode = () => {
    onClose()
    onToggleInputMode()
  }

  const getStateColor = () => {
    switch (state) {
      case 'listening':
        return '#22c55e'
      case 'processing':
        return '#eab308'
      case 'responding':
        return '#3b82f6'
      case 'error':
        return '#ef4444'
      default:
        return '#9ca3af'
    }
  }

  if (!isOpen || !position) {
    return null
  }

  const radius = 85
  const stateColor = getStateColor()

  const menuItems: MenuItem[] = [
    {
      id: 'settings',
      label: 'Settings',
      angle: 180,
      icon: (
        <svg width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
          />
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
          />
        </svg>
      ),
      onClick: handleSettings,
    },
    {
      id: 'inputMode',
      label: inputMode === 'voice' ? 'Text Input' : 'Voice Input',
      angle: 135,
      icon:
        inputMode === 'voice' ? (
          <svg width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
            />
          </svg>
        ) : (
          <svg width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z"
            />
          </svg>
        ),
      onClick: handleToggleInputMode,
    },
  ]

  return (
    <div
      ref={menuRef}
      style={{
        position: 'fixed',
        left: position.x,
        top: position.y,
        zIndex: 9999,
        pointerEvents: isOpen ? 'auto' : 'none',
      }}
    >
      {/* Dashed orbit ring */}
      <div
        style={{
          position: 'absolute',
          left: '50%',
          top: '50%',
          width: radius * 2,
          height: radius * 2,
          transform: 'translate(-50%, -50%)',
          borderRadius: '50%',
          border: `1.5px dashed ${stateColor}40`,
          opacity: isOpen ? 1 : 0,
          transition: 'opacity 0.35s ease',
        }}
      />

      {/* Center dot */}
      <div
        style={{
          position: 'absolute',
          left: '50%',
          top: '50%',
          width: 6,
          height: 6,
          transform: 'translate(-50%, -50%)',
          borderRadius: '50%',
          backgroundColor: stateColor,
          opacity: isOpen ? 0.6 : 0,
          transition: 'opacity 0.3s ease',
        }}
      />

      {menuItems.map((item, index) => {
        const rad = (item.angle * Math.PI) / 180
        const x = Math.cos(rad) * radius
        const y = -Math.sin(rad) * radius

        return (
          <div
            key={item.id}
            style={{
              position: 'absolute',
              left: 0,
              top: 0,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 4,
              transform: `translate(${x}px, ${y}px) translate(-50%, -50%) scale(${isOpen ? 1 : 0})`,
              opacity: isOpen ? 1 : 0,
              transition: `all 0.4s cubic-bezier(0.34, 1.56, 0.64, 1) ${index * 0.07}s`,
            }}
          >
            <button
              onClick={item.onClick}
              title={item.label}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                width: 44,
                height: 44,
                borderRadius: '50%',
                backgroundColor: '#ffffff',
                border: `2px solid ${stateColor}`,
                boxShadow: '0 4px 14px rgba(0,0,0,0.12)',
                color: '#374151',
                cursor: 'pointer',
                padding: 0,
                outline: 'none',
                transition: 'transform 0.2s ease, box-shadow 0.2s ease',
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'scale(1.1)'
                e.currentTarget.style.boxShadow = `0 6px 20px ${stateColor}50`
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'scale(1)'
                e.currentTarget.style.boxShadow = '0 4px 14px rgba(0,0,0,0.12)'
              }}
            >
              {item.icon}
            </button>
            <span
              style={{
                fontSize: 11,
                fontWeight: 500,
                whiteSpace: 'nowrap',
                color: '#4b5563',
                textShadow: '0 1px 3px rgba(255,255,255,0.95)',
                opacity: isOpen ? 1 : 0,
                transition: `opacity 0.3s ease ${0.18 + index * 0.07}s`,
              }}
            >
              {item.label}
            </span>
          </div>
        )
      })}
    </div>
  )
}
