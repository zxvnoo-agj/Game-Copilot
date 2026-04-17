import { useState, useCallback } from 'react'
import { AgentState } from '../services/websocket'

interface SearchResult {
  title: string
  url: string
  source: string
  relevance_score: number
  snippet: string
}

interface SearchData {
  query: string
  summary: string
  video_url: string | null
  qr_code_path: string | null
  video_opened: boolean
  results: SearchResult[]
  status: string
}

interface OverlayProps {
  state: AgentState
  connected: boolean
  text: string
  searchData?: SearchData | null
  onClearSearch?: () => void
}

// 将文本中的 URL 转换为可点击的链接
function renderTextWithLinks(text: string): React.ReactNode {
  if (!text) return text
  
  const urlRegex = /(https?:\/\/[^\s]+)/g
  const parts = text.split(urlRegex)
  
  if (!text.match(urlRegex)) return text
  
  return parts.map((part, index) => {
    if (part.match(urlRegex)) {
      return (
        <a
          key={index}
          href={part}
          target="_blank"
          rel="noopener noreferrer"
          style={{
            color: '#FFE082',
            textDecoration: 'underline',
            cursor: 'pointer',
            pointerEvents: 'auto',
            fontWeight: 600
          }}
          onClick={(e) => e.stopPropagation()}
        >
          {part}
        </a>
      )
    }
    return <span key={index}>{part}</span>
  })
}

export default function Overlay({ state, connected, text, searchData, onClearSearch }: OverlayProps) {
  const [isExpanded, setIsExpanded] = useState(false)
  
  const toggleExpand = useCallback(() => {
    setIsExpanded(prev => !prev)
  }, [])

  // 获取状态颜色
  const getStatusColor = () => {
    switch (state) {
      case 'listening': return 'rgba(50, 205, 50, 0.9)'
      case 'processing': return 'rgba(255, 193, 7, 0.9)'
      case 'responding': return 'rgba(33, 150, 243, 0.9)'
      case 'error': return 'rgba(244, 67, 54, 0.9)'
      default: return 'rgba(100, 100, 100, 0.8)'
    }
  }

  // 获取源站颜色
  const getSourceColor = (source: string): string => {
    switch (source) {
      case 'Bilibili': return '#00A1D6'
      case 'NGA': return '#4A7C59'
      case 'Zhihu': return '#0066FF'
      default: return '#666666'
    }
  }

  // 获取源站图标
  const getSourceIcon = (source: string): string => {
    switch (source) {
      case 'Bilibili': return '📺'
      case 'NGA': return '🎮'
      case 'Zhihu': return '📚'
      default: return '🔗'
    }
  }

  // 如果没有搜索结果，显示状态气泡
  if (!searchData) {
    const getStatusText = () => {
      if (!connected) return 'Connecting...'
      switch (state) {
        case 'listening': return '🎤 Listening...'
        case 'processing': return '🤔 Thinking...'
        case 'responding': return text || '💬 Responding...'
        case 'error': return '⚠️ Error occurred'
        default: return text || '💤 Rest'
      }
    }

    const displayText = getStatusText()
    const hasUrl = typeof displayText === 'string' && /https?:\/\//.test(displayText)

    return (
      <div
        style={{
          position: 'fixed',
          top: '20px',
          right: '20px',
          maxWidth: '320px',
          padding: '10px 16px',
          backgroundColor: getStatusColor(),
          color: 'white',
          borderRadius: '20px',
          fontSize: '14px',
          fontWeight: 500,
          lineHeight: '1.4',
          backdropFilter: 'blur(8px)',
          boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
          zIndex: 999,
          pointerEvents: hasUrl ? 'auto' : 'none',
          transition: 'background-color 0.3s ease',
          animation: 'fadeIn 0.3s ease',
          wordBreak: 'break-all'
        }}
      >
        {typeof displayText === 'string' ? renderTextWithLinks(displayText) : displayText}
      </div>
    )
  }

  // 搜索结果展示模式
  const baseStyle: React.CSSProperties = {
    position: 'fixed',
    top: '20px',
    right: '20px',
    backgroundColor: '#1a1a2e',
    color: '#ffffff',
    borderRadius: '16px',
    boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4)',
    zIndex: 999,
    overflow: 'hidden',
    transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
    display: 'flex',
    flexDirection: 'column',
    border: '1px solid rgba(255, 255, 255, 0.1)',
  }

  const compactStyle: React.CSSProperties = {
    ...baseStyle,
    width: '320px',
    maxHeight: '200px',
  }

  const expandedStyle: React.CSSProperties = {
    ...baseStyle,
    width: '600px',
    maxHeight: '85vh',
    top: '50%',
    right: '50%',
    transform: 'translate(50%, -50%)',
  }

  return (
    <div style={isExpanded ? expandedStyle : compactStyle}>
      {/* 头部 */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        padding: '12px 16px',
        borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
        backgroundColor: 'rgba(0, 0, 0, 0.2)',
        flexShrink: 0,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', overflow: 'hidden' }}>
          <span style={{ fontSize: '16px' }}>🔍</span>
          <span style={{ 
            fontSize: '14px', 
            fontWeight: 600,
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap',
          }}>
            {searchData.query}
          </span>
        </div>
        <div style={{ display: 'flex', gap: '8px', flexShrink: 0 }}>
          <button
            onClick={toggleExpand}
            style={{
              background: 'none',
              border: 'none',
              color: '#ffffff',
              cursor: 'pointer',
              fontSize: '16px',
              padding: '4px',
              borderRadius: '4px',
              opacity: 0.7,
              transition: 'opacity 0.2s',
            }}
            title={isExpanded ? '缩小' : '放大'}
          >
            {isExpanded ? '⛶' : '⛶'}
          </button>
          <button
            onClick={onClearSearch}
            style={{
              background: 'none',
              border: 'none',
              color: '#ffffff',
              cursor: 'pointer',
              fontSize: '18px',
              padding: '4px',
              borderRadius: '4px',
              opacity: 0.7,
              transition: 'opacity 0.2s',
            }}
            title="关闭"
          >
            ×
          </button>
        </div>
      </div>

      {/* 内容区域 */}
      <div style={{
        padding: '16px',
        overflow: 'auto',
        flex: 1,
      }}>
        {/* 智能总结 */}
        <div style={{ marginBottom: '16px' }}>
          <h3 style={{ 
            margin: '0 0 8px 0', 
            fontSize: '13px', 
            fontWeight: 600,
            color: '#00d4ff',
            textTransform: 'uppercase',
            letterSpacing: '0.5px',
          }}>
            📝 智能总结
          </h3>
          <div style={{
            backgroundColor: 'rgba(0, 212, 255, 0.1)',
            border: '1px solid rgba(0, 212, 255, 0.2)',
            borderRadius: '10px',
            padding: '12px',
          }}>
            <p style={{ margin: 0, fontSize: '13px', lineHeight: 1.6, color: '#e0e0e0' }}>
              {searchData.summary}
            </p>
          </div>
        </div>

        {/* 视频链接 */}
        {searchData.video_url && (
          <div style={{ marginBottom: '16px' }}>
            <h3 style={{ 
              margin: '0 0 8px 0', 
              fontSize: '13px', 
              fontWeight: 600,
              color: '#00d4ff',
              textTransform: 'uppercase',
              letterSpacing: '0.5px',
            }}>
              🎬 推荐视频
            </h3>
            <div style={{
              backgroundColor: 'rgba(255, 255, 255, 0.05)',
              borderRadius: '10px',
              padding: '12px',
              display: 'flex',
              flexDirection: 'column',
              gap: '8px',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                {searchData.video_opened ? (
                  <span style={{ color: '#4ade80', fontSize: '12px', fontWeight: 600 }}>✅ 已在外接显示器播放</span>
                ) : (
                  <span style={{ color: '#fbbf24', fontSize: '12px', fontWeight: 600 }}>💻 点击链接查看</span>
                )}
              </div>
              <a
                href={searchData.video_url}
                target="_blank"
                rel="noopener noreferrer"
                style={{
                  color: '#00d4ff',
                  fontSize: '12px',
                  textDecoration: 'none',
                  wordBreak: 'break-all',
                  cursor: 'pointer',
                }}
              >
                {searchData.video_url}
              </a>
            </div>
          </div>
        )}

        {/* 二维码 */}
        {searchData.qr_code_path && (
          <div style={{ marginBottom: '16px' }}>
            <h3 style={{ 
              margin: '0 0 8px 0', 
              fontSize: '13px', 
              fontWeight: 600,
              color: '#00d4ff',
              textTransform: 'uppercase',
              letterSpacing: '0.5px',
            }}>
              📱 扫码观看
            </h3>
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: '8px',
              backgroundColor: 'rgba(255, 255, 255, 0.05)',
              borderRadius: '10px',
              padding: '16px',
            }}>
              <img
                src={`file://${searchData.qr_code_path}`}
                alt="QR Code"
                style={{
                  width: isExpanded ? '180px' : '120px',
                  height: isExpanded ? '180px' : '120px',
                  borderRadius: '8px',
                  backgroundColor: '#ffffff',
                  padding: '6px',
                }}
              />
              <p style={{ margin: 0, color: 'rgba(255, 255, 255, 0.6)', fontSize: '12px' }}>
                用手机扫描二维码观看
              </p>
            </div>
          </div>
        )}

        {/* 搜索结果列表 */}
        {searchData.results && searchData.results.length > 0 && (
          <div>
            <h3 style={{ 
              margin: '0 0 12px 0', 
              fontSize: '13px', 
              fontWeight: 600,
              color: '#00d4ff',
              textTransform: 'uppercase',
              letterSpacing: '0.5px',
            }}>
              🔍 搜索结果 ({searchData.results.length})
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {searchData.results.map((result, index) => (
                <a
                  key={index}
                  href={result.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  style={{
                    display: 'block',
                    padding: '12px',
                    backgroundColor: 'rgba(255, 255, 255, 0.05)',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    borderRadius: '10px',
                    textDecoration: 'none',
                    cursor: 'pointer',
                    transition: 'all 0.2s',
                  }}
                >
                  <div style={{ 
                    display: 'flex', 
                    justifyContent: 'space-between', 
                    alignItems: 'center',
                    marginBottom: '6px',
                  }}>
                    <span style={{
                      padding: '3px 8px',
                      borderRadius: '10px',
                      fontSize: '11px',
                      fontWeight: 600,
                      color: '#ffffff',
                      backgroundColor: getSourceColor(result.source),
                    }}>
                      {getSourceIcon(result.source)} {result.source}
                    </span>
                    <span style={{ fontSize: '11px', color: 'rgba(255, 255, 255, 0.5)' }}>
                      相关度: {(result.relevance_score * 100).toFixed(0)}%
                    </span>
                  </div>
                  <h4 style={{ 
                    margin: '0 0 4px 0', 
                    fontSize: '13px', 
                    fontWeight: 600,
                    color: '#ffffff',
                  }}>
                    {result.title}
                  </h4>
                  <p style={{ 
                    margin: 0, 
                    fontSize: '12px', 
                    color: 'rgba(255, 255, 255, 0.6)',
                    lineHeight: 1.5,
                  }}>
                    {result.snippet}
                  </p>
                </a>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
