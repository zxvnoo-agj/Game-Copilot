import { useEffect, useState, useCallback } from 'react'

interface AuthModalProps {
  provider: string
  qrcodeData: string
  qrcodeTerminal?: string
  expiresAt: string
  status: 'pending' | 'scanning' | 'confirming' | 'done' | 'timeout' | 'error'
  message: string
  nextStep?: string
  onCancel: () => void
  onRetry: () => void
}

interface TimeLeft {
  minutes: number
  seconds: number
}

export default function AuthModal({
  provider,
  qrcodeData,
  qrcodeTerminal,
  expiresAt,
  status,
  message,
  nextStep,
  onCancel,
  onRetry,
}: AuthModalProps) {
  const [timeLeft, setTimeLeft] = useState<TimeLeft>({ minutes: 3, seconds: 0 })
  const [isExpired, setIsExpired] = useState(false)

  // Calculate time remaining
  const calculateTimeLeft = useCallback((): TimeLeft => {
    const expiration = new Date(expiresAt).getTime()
    const now = new Date().getTime()
    const difference = expiration - now

    if (difference <= 0) {
      return { minutes: 0, seconds: 0 }
    }

    return {
      minutes: Math.floor((difference % (1000 * 60 * 60)) / (1000 * 60)),
      seconds: Math.floor((difference % (1000 * 60)) / 1000),
    }
  }, [expiresAt])

  // Update timer
  useEffect(() => {
    const timer = setInterval(() => {
      const remaining = calculateTimeLeft()
      setTimeLeft(remaining)

      if (remaining.minutes === 0 && remaining.seconds === 0) {
        setIsExpired(true)
        clearInterval(timer)
      }
    }, 1000)

    // Initial calculation
    setTimeLeft(calculateTimeLeft())

    return () => clearInterval(timer)
  }, [calculateTimeLeft])

  // Get status display info
  const getStatusInfo = () => {
    switch (status) {
      case 'pending':
        return {
          icon: '⏳',
          color: '#fbbf24',
          title: '等待扫码',
        }
      case 'scanning':
        return {
          icon: '📱',
          color: '#60a5fa',
          title: '已扫码',
        }
      case 'confirming':
        return {
          icon: '✅',
          color: '#4ade80',
          title: '确认中',
        }
      case 'done':
        return {
          icon: '🎉',
          color: '#22c55e',
          title: '登录成功',
        }
      case 'timeout':
        return {
          icon: '⏰',
          color: '#ef4444',
          title: '已过期',
        }
      case 'error':
        return {
          icon: '❌',
          color: '#ef4444',
          title: '登录失败',
        }
      default:
        return {
          icon: '⏳',
          color: '#fbbf24',
          title: '等待中',
        }
    }
  }

  const statusInfo = getStatusInfo()

  // Render QR code section
  const renderQRCode = () => {
    if (status === 'timeout' || status === 'error') {
      return (
        <div style={styles.qrPlaceholder}>
          <div style={{ fontSize: '48px', marginBottom: '12px' }}>{statusInfo.icon}</div>
          <p style={styles.qrPlaceholderText}>二维码已过期</p>
        </div>
      )
    }

    if (qrcodeData) {
      return (
        <img
          src={qrcodeData}
          alt="Bilibili QR Code"
          style={styles.qrImage}
        />
      )
    }

    if (qrcodeTerminal) {
      return (
        <pre style={styles.terminalQR}>{qrcodeTerminal}</pre>
      )
    }

    return (
      <div style={styles.qrPlaceholder}>
        <div style={styles.spinner}></div>
        <p style={styles.qrPlaceholderText}>生成二维码中...</p>
      </div>
    )
  }

  return (
    <div style={styles.overlay}>
      <div style={styles.container}>
        {/* Header */}
        <div style={styles.header}>
          <h2 style={styles.title}>
            <span style={{ marginRight: '8px' }}>🔐</span>
            {provider === 'bilibili' ? '哔哩哔哩登录' : '登录认证'}
          </h2>
          <button style={styles.closeButton} onClick={onCancel}>
            ×
          </button>
        </div>

        {/* Status Indicator */}
        <div style={styles.statusBar}>
          <span style={{ ...styles.statusIcon, color: statusInfo.color }}>
            {statusInfo.icon}
          </span>
          <span style={{ ...styles.statusText, color: statusInfo.color }}>
            {statusInfo.title}
          </span>
        </div>

        {/* QR Code Section */}
        <div style={styles.qrSection}>
          {renderQRCode()}

          {/* Timer */}
          {!isExpired && status !== 'done' && status !== 'error' && (
            <div style={styles.timer}>
              <span style={styles.timerLabel}>剩余时间：</span>
              <span style={styles.timerValue}>
                {String(timeLeft.minutes).padStart(2, '0')}:
                {String(timeLeft.seconds).padStart(2, '0')}
              </span>
            </div>
          )}
        </div>

        {/* Instructions */}
        <div style={styles.instructions}>
          <p style={styles.message}>{message}</p>
          {nextStep && <p style={styles.nextStep}>{nextStep}</p>}
        </div>

        {/* Steps Guide */}
        <div style={styles.stepsGuide}>
          <div style={{ ...styles.step, opacity: status === 'pending' ? 1 : 0.5 }}>
            <span style={styles.stepNumber}>1</span>
            <span>打开哔哩哔哩App</span>
          </div>
          <div style={{ ...styles.step, opacity: status === 'scanning' || status === 'pending' ? 1 : 0.5 }}>
            <span style={styles.stepNumber}>2</span>
            <span>点击右上角扫码图标</span>
          </div>
          <div style={{ ...styles.step, opacity: status === 'confirming' || status === 'scanning' ? 1 : 0.5 }}>
            <span style={styles.stepNumber}>3</span>
            <span>扫描二维码</span>
          </div>
          <div style={{ ...styles.step, opacity: status === 'done' ? 1 : 0.5 }}>
            <span style={styles.stepNumber}>4</span>
            <span>在手机上确认登录</span>
          </div>
        </div>

        {/* Footer Actions */}
        <div style={styles.footer}>
          {isExpired || status === 'timeout' ? (
            <button style={styles.retryButton} onClick={onRetry}>
              🔄 重新生成二维码
            </button>
          ) : (
            <button style={styles.cancelButton} onClick={onCancel}>
              跳过 / 取消
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

const styles: Record<string, React.CSSProperties> = {
  overlay: {
    position: 'fixed',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.8)',
    display: 'flex',
    justifyContent: 'center',
    alignItems: 'center',
    zIndex: 3000,
  },
  container: {
    backgroundColor: '#1a1a2e',
    borderRadius: '16px',
    width: '90%',
    maxWidth: '400px',
    overflow: 'hidden',
    boxShadow: '0 20px 60px rgba(0, 0, 0, 0.5)',
    border: '1px solid rgba(255, 255, 255, 0.1)',
  },
  header: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: '20px 24px',
    borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
  },
  title: {
    margin: 0,
    fontSize: '18px',
    fontWeight: 600,
    color: '#ffffff',
    display: 'flex',
    alignItems: 'center',
  },
  closeButton: {
    background: 'none',
    border: 'none',
    color: '#ffffff',
    fontSize: '28px',
    cursor: 'pointer',
    padding: '0',
    width: '32px',
    height: '32px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: '8px',
    transition: 'background-color 0.2s',
  },
  statusBar: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '8px',
    padding: '12px 24px',
    backgroundColor: 'rgba(255, 255, 255, 0.05)',
    borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
  },
  statusIcon: {
    fontSize: '20px',
  },
  statusText: {
    fontSize: '14px',
    fontWeight: 600,
  },
  qrSection: {
    padding: '24px',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: '16px',
  },
  qrImage: {
    width: '200px',
    height: '200px',
    borderRadius: '12px',
    backgroundColor: '#ffffff',
    padding: '12px',
    boxShadow: '0 4px 12px rgba(0, 0, 0, 0.3)',
  },
  terminalQR: {
    fontFamily: 'monospace',
    fontSize: '8px',
    lineHeight: '8px',
    color: '#ffffff',
    backgroundColor: '#000000',
    padding: '16px',
    borderRadius: '8px',
    overflow: 'auto',
    maxWidth: '100%',
  },
  qrPlaceholder: {
    width: '200px',
    height: '200px',
    borderRadius: '12px',
    backgroundColor: 'rgba(255, 255, 255, 0.05)',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '12px',
  },
  qrPlaceholderText: {
    margin: 0,
    color: 'rgba(255, 255, 255, 0.5)',
    fontSize: '14px',
  },
  spinner: {
    width: '40px',
    height: '40px',
    border: '4px solid rgba(255, 255, 255, 0.1)',
    borderTopColor: '#00d4ff',
    borderRadius: '50%',
    animation: 'spin 1s linear infinite',
  },
  timer: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    padding: '8px 16px',
    backgroundColor: 'rgba(0, 212, 255, 0.1)',
    borderRadius: '20px',
  },
  timerLabel: {
    color: 'rgba(255, 255, 255, 0.6)',
    fontSize: '13px',
  },
  timerValue: {
    color: '#00d4ff',
    fontSize: '16px',
    fontWeight: 600,
    fontFamily: 'monospace',
  },
  instructions: {
    padding: '0 24px 16px',
    textAlign: 'center',
  },
  message: {
    margin: '0 0 8px 0',
    color: '#ffffff',
    fontSize: '14px',
    lineHeight: 1.5,
  },
  nextStep: {
    margin: 0,
    color: 'rgba(255, 255, 255, 0.6)',
    fontSize: '13px',
    fontStyle: 'italic',
  },
  stepsGuide: {
    padding: '0 24px 16px',
    display: 'flex',
    flexDirection: 'column',
    gap: '8px',
  },
  step: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    color: 'rgba(255, 255, 255, 0.8)',
    fontSize: '13px',
    transition: 'opacity 0.3s',
  },
  stepNumber: {
    width: '24px',
    height: '24px',
    borderRadius: '50%',
    backgroundColor: 'rgba(0, 212, 255, 0.2)',
    color: '#00d4ff',
    display: 'flex',
    alignItems: 'center',
                    justifyContent: 'center',
    fontSize: '12px',
    fontWeight: 600,
    flexShrink: 0,
  },
  footer: {
    padding: '16px 24px 24px',
    display: 'flex',
    justifyContent: 'center',
    borderTop: '1px solid rgba(255, 255, 255, 0.1)',
  },
  cancelButton: {
    padding: '12px 24px',
    backgroundColor: 'rgba(255, 255, 255, 0.1)',
    color: 'rgba(255, 255, 255, 0.8)',
    border: '1px solid rgba(255, 255, 255, 0.2)',
    borderRadius: '8px',
    fontSize: '14px',
    fontWeight: 500,
    cursor: 'pointer',
    transition: 'all 0.2s',
  },
  retryButton: {
    padding: '12px 24px',
    backgroundColor: '#00d4ff',
    color: '#1a1a2e',
    border: 'none',
    borderRadius: '8px',
    fontSize: '14px',
    fontWeight: 600,
    cursor: 'pointer',
    transition: 'all 0.2s',
  },
}