import { useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import Markdown from 'react-markdown'
import gfm from 'remark-gfm'
import {
  ArrowUpRight,
  ChevronDown,
  Database,
  FileText,
  LoaderCircle,
  Plus,
  RefreshCw,
  SendHorizontal,
  Info,
} from 'lucide-react'
import { api, type Answer, useDocs, useHistory } from './api'

const suggestions = [
  [
    ['calendar', '年假需要提前几天申请？'],
    ['wallet', '出差住宿费的报销标准是什么？'],
    ['clock', '忘记打卡应该怎么处理？'],
    ['heart', '请病假需要提交什么证明？'],
  ],
  [
    ['shield', '公司文件可以上传到个人网盘吗？'],
    ['clock', '公司的正常工作时间是什么？'],
    ['wallet', '出差结束后多久内需要报销？'],
    ['star', '公司主要提供哪些产品和服务？'],
  ],
  [
    ['heart', '员工遇到利益冲突应该如何处理？'],
    ['shield', '工作电脑丢失后该怎么办？'],
    ['calendar', '申请年假的流程是什么？'],
    ['wallet', '报销需要准备哪些材料？'],
  ],
]

function Welcome({ choose }: { choose: (text: string) => void }) {
  const [batch, setBatch] = useState(0)
  return (
    <>
      <section className="hero panel">
        <div className="hero-copy">
          <div className="tag">
            <span>✦</span> AI KNOWLEDGE BASE
          </div>
          <h1>
            你好，我是<span>知宝团子</span>！
          </h1>
          <p>你的企业知识助手，有什么想问的？</p>
        </div>
        <img src="/reader.png" alt="" className="reader" />
      </section>
      <section className="suggestions">
        <div className="flex items-center justify-between mb-3">
          <h2>
            <img src="/star.png" alt="" />
            猜你想问
          </h2>
          <button className="plain" onClick={() => setBatch((batch + 1) % suggestions.length)}>
            <RefreshCw />
            换一批
          </button>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4">
          {suggestions[batch].map(([icon, text]) => (
            <button className="idea" key={text} onClick={() => choose(text)}>
              <img src={'/' + icon + '.png'} alt="" />
              {text}
              <ArrowUpRight className="ml-auto" />
            </button>
          ))}
        </div>
      </section>
    </>
  )
}

function Result({ answer: a }: { answer: Answer }) {
  return (
    <>
      <div className="markdown">
        <Markdown
          remarkPlugins={[gfm]}
          skipHtml
          components={{ img: () => null, a: ({ children }) => <span>{children}</span> }}
        >
          {a.answer}
        </Markdown>
      </div>
      {!a.citations.length ? (
        <p className="muted pt-4">
          {a.retrieval_results.length
            ? '缺少可核实的引用，请尝试更具体的问题。'
            : '没有检索到相关片段，请换个问法或添加文档。'}
        </p>
      ) : (
        <section className="mt-6">
          <h3 className="font-bold mb-3">引用来源</h3>
          {a.citations.map((c) => (
            <details key={c.index}>
              <summary>
                <FileText />
                <span>
                  [{c.index}] {c.document_name} ·{' '}
                  {c.page_number ? '第 ' + c.page_number + ' 页' : '第 ' + c.paragraph_number + ' 段'}{' '}
                  {c.section && ' / ' + c.section}
                </span>
                <ChevronDown className="ml-auto" />
              </summary>
              <p>{a.retrieval_results.find((r) => r.chunk_id === c.chunk_id)?.content}</p>
            </details>
          ))}
        </section>
      )}
    </>
  )
}

export default function Chat() {
  const docs = useDocs()
  const [params, setParams] = useSearchParams()
  const current = params.get('id')
  const history = useHistory()
  const [text, setText] = useState('')
  const input = useRef<HTMLTextAreaElement>(null)
  const queryClient = useQueryClient()
  const chat = useMutation({
    mutationFn: (question: string) =>
      api<Answer>('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
      }),
    onSuccess: (a) => {
      queryClient.setQueryData<Answer[]>(['history'], (prior) => [a, ...(prior ?? [])].slice(0, 50))
      setParams({ id: a.request_id })
      setText('')
    },
  })
  const answer = history.data?.find((a) => a.request_id === current)
  const send = () => {
    if (!text.trim() || chat.isPending) return
    setParams({})
    chat.mutate(text.trim())
    window.scrollTo(0, 0)
  }
  return (
    <>
      {!current && (chat.isIdle || chat.isSuccess) ? (
        <Welcome
          choose={(value) => {
            setText(value)
            input.current?.focus()
          }}
        />
      ) : (
        <section className="conversation">
          <div className="flex items-center justify-between mb-4">
            <h2>
              <img src="/dango.png" alt="" />
              知识问答
            </h2>
            <button
              className="btn"
              disabled={chat.isPending}
              onClick={() => {
                chat.reset()
                setParams({})
                setText('')
              }}
            >
              <Plus />
              新问答
            </button>
          </div>
          <div className="question">{current ? answer?.question : chat.variables}</div>
          <div className="panel answer" aria-live="polite">
            <h3 className="flex items-center gap-2 font-bold mb-4">
              <img width="36" src="/dango.png" alt="" />
              知宝团子
            </h3>
            {current ? (
              answer ? (
                <Result answer={answer} />
              ) : history.isPending ? (
                '正在加载…'
              ) : (
                '这条问答已清除或无法读取。'
              )
            ) : chat.isPending ? (
              <p className="flex gap-2">
                <LoaderCircle className="animate-spin" />
                正在检索知识库并整理回答…
              </p>
            ) : (
              chat.error && <p role="alert">{chat.error.message}</p>
            )}
          </div>
        </section>
      )}
      <form
        className="composer panel"
        onSubmit={(e) => {
          e.preventDefault()
          send()
        }}
      >
        <textarea
          ref={input}
          rows={2}
          maxLength={1000}
          aria-label="输入问题"
          placeholder="输入你的问题，按 Enter 发送，Shift + Enter 换行"
          value={text}
          onChange={(e) => setText(e.target.value)}
          disabled={chat.isPending}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault()
              send()
            }
          }}
        />
        <div className="flex items-center justify-between">
          <Link className="kb" to="/documents">
            <Database />
            {docs.data
              ? '知识库 · ' + docs.data.filter((d) => d.status === 'ready').length + ' 份文档'
              : docs.isPending
                ? '读取中…'
                : '知识库离线'}
          </Link>
          <div className="flex items-center gap-4">
            <small>{text.length} / 1000</small>
            <button className="btn primary" disabled={!text.trim() || chat.isPending}>
              {chat.isPending ? '回答中' : '发送'}
              <SendHorizontal />
            </button>
          </div>
        </div>
      </form>
      <footer>
        <Info />
        回答由 AI 基于知识库生成，请以原始制度文件为准
      </footer>
    </>
  )
}
