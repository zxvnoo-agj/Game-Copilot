import { useEffect } from 'react'
import { websocketService } from '../services/websocket'

interface SearchResult {
  title: string
  url: string
  source: string
  relevance_score: number
  snippet: string
}

export interface SearchResultsData {
  search_id: string
  query: string
  sources: string[]
  results: SearchResult[]
  summary: string
  video_url: string | null
  qr_code_path: string | null
  video_opened: boolean
  status: string
}

interface SearchResultsProps {
  onResultsReceived?: (data: SearchResultsData) => void
}

export default function SearchResults({ onResultsReceived }: SearchResultsProps) {
  useEffect(() => {
    // Guide search results handler
    const unsubscribeResults = websocketService.on('GUIDE_SEARCH_RESULTS', (payload) => {
      const data = payload as SearchResultsData
      onResultsReceived?.(data)
    })

    return () => {
      unsubscribeResults()
    }
  }, [onResultsReceived])

  // 这个组件不渲染任何UI，只负责数据管理
  return null
}
