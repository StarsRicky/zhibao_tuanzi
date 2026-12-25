import { createRoot } from 'react-dom/client'
import { useRef } from 'react'
import { BrowserRouter, NavLink, Routes, Route, Link, Navigate } from 'react-router-dom'
import {
  QueryClient,
  QueryClientProvider,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import { FolderOpen, MessageCircleMore, History, X, Trash2 } from 'lucide-react'
import '@fontsource/vt323/latin-400.css'
import '@fontsource/jetbrains-mono/latin-400.css'
import './style.css'
import { api, useHistory } from './api'
import Chat from './Chat'
import Documents from './Documents'

const client = new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 3000 } } })

function Header() {
  const dialog = useRef<HTMLDialogElement>(null)
  const ready = useQuery({
    queryKey: ['ready'],
    queryFn: () => api<{ max_upload_mb: number }>('/ready'),
    refetchInterval: 30000,
  })
  const history = useHistory()
  const queryClient = useQueryClient()
  const clear = useMutation({
    mutationFn: () => api('/chat/history', { method: 'DELETE' }),
    onSuccess: () => queryClient.setQueryData(['history'], []),
  })
  return (
    <>
      <header>
        <div className="head-inner">
          <Link className="brand" to="/">
            <img src="/dango.png" alt="" />
            知宝团子
          </Link>
          <nav>
            <NavLink to="/" end>
              <MessageCircleMore />
              知识问答
            </NavLink>
            <NavLink to="/documents">
              <FolderOpen />
              文档管理
            </NavLink>
          </nav>
          <div className="flex items-center gap-6">
            <span className="online">
              <i className={ready.isSuccess ? 'on' : ''} />
              {ready.isSuccess ? '系统在线' : ready.isPending ? '连接中' : '服务离线'}
            </span>
            <button
              className="btn history-btn"
              aria-label="问答历史"
              onClick={() => {
                dialog.current?.showModal()
                history.refetch()
              }}
            >
              <History />
              <span>问答历史</span>
            </button>
          </div>
        </div>
      </header>
      <dialog ref={dialog} aria-labelledby="history-title">
        <div className="flex items-center justify-between">
          <h2 id="history-title">
            <History />
            问答历史
          </h2>
          <button className="icon" aria-label="关闭" onClick={() => dialog.current?.close()}>
            <X />
          </button>
        </div>
        {history.isPending ? (
          <p>正在读取…</p>
        ) : history.error ? (
          <p role="alert">{history.error.message}</p>
        ) : !history.data.length ? (
          <p className="muted py-8 text-center">还没有问答记录</p>
        ) : (
          <>
            <div className="my-4">
              {history.data.map((a) => (
                <Link
                  className="history-row"
                  key={a.request_id}
                  to={'/?id=' + a.request_id}
                  onClick={() => dialog.current?.close()}
                >
                  <b>{a.question}</b>
                  <small>{new Date(a.created_at).toLocaleString('zh-CN')}</small>
                </Link>
              ))}
            </div>
            <button
              className="plain danger"
              disabled={clear.isPending}
              onClick={() => {
                if (confirm('清空所有问答历史？此操作不可撤销。')) clear.mutate()
              }}
            >
              <Trash2 />
              清空历史
            </button>
            {clear.error && <p role="alert">{clear.error.message}</p>}
          </>
        )}
      </dialog>
    </>
  )
}

createRoot(document.getElementById('root')!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <Header />
      <main>
        <Routes>
          <Route path="/" element={<Chat />} />
          <Route path="/documents" element={<Documents />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </BrowserRouter>
  </QueryClientProvider>,
)
