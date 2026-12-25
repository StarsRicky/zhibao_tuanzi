import { useQuery } from '@tanstack/react-query'

export type Doc = {
  id: string
  original_name: string
  file_type: 'pdf' | 'docx'
  file_size: number
  chunk_count: number
  status: 'failed' | 'pending' | 'processing' | 'ready'
  error_message?: string
  created_at: string
}
export type Answer = {
  request_id: string
  question: string
  answer: string
  created_at: string
  citations: {
    index: number
    chunk_id: string
    document_name: string
    page_number: number | null
    paragraph_number: number | null
    section: string | null
  }[]
  retrieval_results: { chunk_id: string; content: string }[]
}

export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch('/api' + path, options).catch(() => {
    throw new Error('无法连接服务器，请检查网络')
  })
  if (res.status === 204) return undefined as T
  const data = await res.json().catch(() => null)
  if (!res.ok || !data) throw new Error(data?.error?.message || '服务暂时不可用，请稍后重试')
  return data
}

export const useDocs = () =>
  useQuery({
    queryKey: ['docs'],
    queryFn: () => api<Doc[]>('/documents'),
    refetchInterval: (query) =>
      query.state.data?.some((d) => ['pending', 'processing'].includes(d.status)) ? 1200 : 30000,
  })
export const useHistory = () =>
  useQuery({ queryKey: ['history'], queryFn: () => api<Answer[]>('/chat/history') })
