import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import AuthModal from '../AuthModal'

describe('AuthModal', () => {
  const defaultProps = {
    provider: 'bilibili',
    qrcodeData: 'data:image/png;base64,test123',
    qrcodeTerminal: '███████',
    expiresAt: new Date(Date.now() + 180000).toISOString(),
    status: 'pending' as const,
    message: 'Please scan the QR code with Bilibili App',
    nextStep: 'Use your Bilibili mobile app to scan',
    onCancel: vi.fn(),
    onRetry: vi.fn(),
  }

  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.clearAllMocks()
  })

  it('renders QR code image correctly', () => {
    render(<AuthModal {...defaultProps} />)
    
    const qrImage = screen.getByAltText('Bilibili QR Code')
    expect(qrImage).toBeInTheDocument()
    expect(qrImage).toHaveAttribute('src', 'data:image/png;base64,test123')
  })

  it('shows correct status indicator for pending state', () => {
    render(<AuthModal {...defaultProps} status="pending" />)
    
    expect(screen.getByText('等待扫码')).toBeInTheDocument()
  })

  it('shows correct status indicator for scanning state', () => {
    render(<AuthModal {...defaultProps} status="scanning" />)
    
    expect(screen.getByText('已扫码')).toBeInTheDocument()
  })

  it('shows correct status indicator for confirming state', () => {
    render(<AuthModal {...defaultProps} status="confirming" />)
    
    expect(screen.getByText('确认中')).toBeInTheDocument()
  })

  it('shows correct status indicator for done state', () => {
    render(<AuthModal {...defaultProps} status="done" />)
    
    expect(screen.getByText('登录成功')).toBeInTheDocument()
  })

  it('shows correct status indicator for timeout state', () => {
    render(<AuthModal {...defaultProps} status="timeout" />)
    
    expect(screen.getByText('已过期')).toBeInTheDocument()
  })

  it('shows correct status indicator for error state', () => {
    render(<AuthModal {...defaultProps} status="error" />)
    
    expect(screen.getByText('登录失败')).toBeInTheDocument()
  })

  it('calls onCancel when skip button is clicked', () => {
    render(<AuthModal {...defaultProps} />)
    
    const cancelButton = screen.getByText('跳过 / 取消')
    fireEvent.click(cancelButton)
    
    expect(defaultProps.onCancel).toHaveBeenCalledTimes(1)
  })

  it('calls onRetry when retry button is clicked in timeout state', () => {
    render(<AuthModal {...defaultProps} status="timeout" />)
    
    const retryButton = screen.getByText('🔄 重新生成二维码')
    fireEvent.click(retryButton)
    
    expect(defaultProps.onRetry).toHaveBeenCalledTimes(1)
  })

  it('shows retry button when QR code is expired', async () => {
    const expiredProps = {
      ...defaultProps,
      expiresAt: new Date(Date.now() - 1000).toISOString(),
    }
    
    render(<AuthModal {...expiredProps} />)
    
    // Fast-forward to trigger expiration check
    vi.advanceTimersByTime(1000)
    
    await waitFor(() => {
      expect(screen.getByText('🔄 重新生成二维码')).toBeInTheDocument()
    })
  })

  it('displays the message and next step correctly', () => {
    render(<AuthModal {...defaultProps} />)
    
    expect(screen.getByText(defaultProps.message)).toBeInTheDocument()
    expect(screen.getByText(defaultProps.nextStep as string)).toBeInTheDocument()
  })

  it('renders terminal QR code when image is not available', () => {
    render(<AuthModal {...defaultProps} qrcodeData="" qrcodeTerminal="terminal qr" />)
    
    const terminalQR = screen.getByText('terminal qr')
    expect(terminalQR).toBeInTheDocument()
    expect(terminalQR.tagName).toBe('PRE')
  })

  it('renders loading placeholder when no QR data is available', () => {
    render(<AuthModal {...defaultProps} qrcodeData="" qrcodeTerminal="" />)
    
    expect(screen.getByText('生成二维码中...')).toBeInTheDocument()
  })

  it('renders expired placeholder in error/timeout state', () => {
    render(<AuthModal {...defaultProps} status="timeout" />)
    
    expect(screen.getByText('二维码已过期')).toBeInTheDocument()
  })

  it('shows countdown timer correctly', async () => {
    const futureDate = new Date(Date.now() + 120000) // 2 minutes
    render(<AuthModal {...defaultProps} expiresAt={futureDate.toISOString()} />)
    
    // Timer should show around 02:00
    await waitFor(() => {
      const timerValue = screen.getByText(/\d{2}:\d{2}/)
      expect(timerValue).toBeInTheDocument()
    })
  })

  it('updates timer as time passes', async () => {
    const futureDate = new Date(Date.now() + 120000)
    render(<AuthModal {...defaultProps} expiresAt={futureDate.toISOString()} />)
    
    // Fast-forward 5 seconds
    vi.advanceTimersByTime(5000)
    
    await waitFor(() => {
      const timerValue = screen.getByText(/01:5\d/)
      expect(timerValue).toBeInTheDocument()
    })
  })

  it('renders Bilibili-specific title for bilibili provider', () => {
    render(<AuthModal {...defaultProps} provider="bilibili" />)
    
    expect(screen.getByText('哔哩哔哩登录')).toBeInTheDocument()
  })
})