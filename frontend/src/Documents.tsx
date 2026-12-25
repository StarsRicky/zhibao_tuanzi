import { useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { FileText, FolderOpen, RefreshCw, Trash2, UploadCloud } from 'lucide-react'
import { api, useDocs } from './api'

const status = { ready: '已就绪', pending: '排队中', processing: '处理中', failed: '处理失败' }
export default function Documents() {
  const docs = useDocs()
  const client = useQueryClient()
  const ready = useQuery({
    queryKey: ['ready'],
    queryFn: () => api<{ max_upload_mb: number }>('/ready'),
  })
  const input = useRef<HTMLInputElement>(null)
  const [drag, setDrag] = useState(false)
  const action = useMutation({
    mutationFn: async (op: { files: File[] } | { id: string; retry?: boolean }) => {
      if ('files' in op) {
        const errors = []
        for (const file of op.files) {
          const data = new FormData()
          data.append('file', file)
          try {
            await api('/documents/upload', { method: 'POST', body: data })
          } catch (e) {
            errors.push(file.name + '：' + (e as Error).message)
          }
        }
        if (errors.length) throw new Error(errors.join('；'))
      } else
        await api('/documents/' + op.id + (op.retry ? '/retry' : ''), {
          method: op.retry ? 'POST' : 'DELETE',
        })
    },
    onSettled: () => client.invalidateQueries({ queryKey: ['docs'] }),
  })
  const upload = (files: FileList | null) => {
    if (files?.length && !action.isPending) action.mutate({ files: Array.from(files) })
  }
  return (
    <>
      <h1 className="page-title">
        <FolderOpen />
        文档管理
      </h1>
      <section
        className={'panel drop ' + (drag ? 'drag' : '')}
        onDragOver={(e) => {
          e.preventDefault()
          setDrag(true)
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDrag(false)
          upload(e.dataTransfer.files)
        }}
      >
        <UploadCloud size={40} />
        <b>拖放文件到这里，或选择文件上传</b>
        <p>支持 PDF、DOCX，单个文件最大 {ready.data?.max_upload_mb ?? 20} MB</p>
        <input
          ref={input}
          type="file"
          hidden
          multiple
          accept=".pdf,.docx"
          onChange={(e) => {
            upload(e.target.files)
            e.target.value = ''
          }}
        />
        <button
          className="btn primary"
          disabled={action.isPending}
          onClick={() => input.current?.click()}
        >
          {action.isPending ? '处理中…' : '选择文件'}
        </button>
      </section>
      {action.error && (
        <p className="my-4" role="alert">
          {action.error.message}
        </p>
      )}
      <div className="flex justify-between items-center mb-4">
        <h2>
          <img src="/star.png" alt="" />
          知识库文档 {docs.data?.length}
        </h2>
        <button className="plain" onClick={() => docs.refetch()}>
          <RefreshCw className={docs.isFetching ? 'animate-spin' : ''} />
          刷新
        </button>
      </div>
      <section className="panel">
        {docs.error ? (
          <p role="alert" className="p-6">
            {docs.error.message}
          </p>
        ) : docs.isPending ? (
          <p className="p-6">正在读取…</p>
        ) : docs.data.length === 0 ? (
          <div className="muted text-center p-8">
            <img className="mx-auto mb-3" width="56" alt="" src="/dango.png" />
            还没有文档，上传第一份制度文件吧！
          </div>
        ) : (
          docs.data.map((d) => (
            <div key={d.id} className="doc">
              <FileText />
              <div className="flex-1 min-w-0">
                <b>{d.original_name}</b>
                <p className="muted">
                  {d.file_type.toUpperCase()} · {Math.ceil(d.file_size / 1024)} KB · {d.chunk_count}{' '}
                  个片段 · {new Date(d.created_at).toLocaleDateString('zh-CN')}
                </p>
                {d.error_message && <p role="alert">{d.error_message}</p>}
              </div>
              <div className="flex items-center gap-2">
                <strong className={d.status}>{status[d.status]}</strong>
                {d.status === 'failed' && (
                  <button
                    className="plain"
                    disabled={action.isPending}
                    onClick={() => action.mutate({ id: d.id, retry: true })}
                  >
                    <RefreshCw />
                    重试
                  </button>
                )}
                <button
                  className="icon danger"
                  title="删除文档"
                  aria-label={'删除 ' + d.original_name}
                  disabled={action.isPending || d.status === 'processing'}
                  onClick={() => {
                    if (confirm('删除“' + d.original_name + '”及全部关联索引？'))
                      action.mutate({ id: d.id })
                  }}
                >
                  <Trash2 />
                </button>
              </div>
            </div>
          ))
        )}
      </section>
    </>
  )
}
