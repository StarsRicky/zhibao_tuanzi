<div align="center">

# 🍡 知宝团子

### `YOUR COZY KNOWLEDGE BASE`

把 PDF、DOCX 变成可以提问、检索和核对的知识库。  
让制度资料不再藏在文件夹深处，而是变成随时可以询问的小助手。

<br />

[![React](https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=white)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Python_3.11%2B-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![FAISS](https://img.shields.io/badge/FAISS-Vector_Search-3B82F6?style=flat-square)](https://github.com/facebookresearch/faiss)
[![SQLite](https://img.shields.io/badge/SQLite-WAL-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)](https://www.docker.com/)

<br />

```text
┌────────────────────────────────────────────────────┐
│  KNOWLEDGE-DANGO.EXE                        ● ● ●  │
├────────────────────────────────────────────────────┤
│                                                    │
│             .-""""-.                               │
│           .'  🍡    '.       你好呀！               │
│          /            \      今天想查什么资料？     │
│          \            /                             │
│           '.        .'       STATUS: READY         │
│             '-....-'                               │
│                                                    │
│   [ UPLOAD ]  [ ASK ]  [ SOURCES ]  [ HISTORY ]    │
│                                                    │
└────────────────────────────────────────────────────┘
```

</div>

---

## ✦ 关于知宝团子

员工想查询请假材料、差旅标准或安全要求时，往往需要在多份制度文件中反复翻找。

**知宝团子**可以将 PDF、DOCX 文档构建成可检索的知识库，用户直接提问后，系统会根据真实文档片段生成回答，并提供可展开的原文引用。

适合：

- 小团队内部知识库
- 制度文件检索
- 企业文档问答
- RAG 技术演示
- 作品集项目展示

> `MAIN QUEST`：让每个回答都能找到来源，让每份制度都更容易被理解。

## ✦ 核心功能

### 📚 知识库管理

- 批量选择或拖放 PDF、DOCX 文件
- 逐个校验文件格式与大小
- 展示排队、处理中、已就绪和失败状态
- 支持失败任务重试
- 支持删除文档及其关联片段
- 使用 SHA-256 对文件去重
- 后台单线程处理文档任务
- 服务重启后继续处理等待中的任务

### 💬 文档问答

- 提供示例问题
- 支持 Markdown 回答
- 支持按 `Enter` 发送
- 支持按 `Shift + Enter` 换行
- 保存最近的问答历史
- 支持清空历史
- 返回带定位信息的原文引用
- 点击引用卡片即可展开对应片段

### 🔎 可靠检索

- 基于向量相似度检索文档片段
- 返回片段 ID、原文、相似度、文件名和位置
- 支持相似度阈值过滤
- 无命中时明确提示当前知识库无法确定
- 回答中的引用编号会经过后端校验
- 引用卡片只使用真实检索结果生成

## ✦ 技术装备

| 模块         | 技术选型                                 |
| :----------- | :--------------------------------------- |
| 🖥️ 页面       | React 18、Vite、TypeScript、Tailwind CSS |
| 🧭 路由与数据 | React Router、TanStack Query             |
| ✨ UI 图标    | lucide-react                             |
| 📝 内容渲染   | react-markdown                           |
| ⚙️ 服务端     | Python 3.11 / 3.12、FastAPI、Uvicorn     |
| ✅ 参数配置   | Pydantic Settings                        |
| 🌐 HTTP 请求  | httpx                                    |
| 📄 文档解析   | PyMuPDF、python-docx                     |
| ✂️ 文本切分   | LangChain Text Splitter                  |
| 🧮 向量处理   | NumPy、FAISS                             |
| 🗄️ 数据存储   | SQLite、本地文件                         |
| 🚀 部署       | Docker Compose、Caddy                    |

## ✦ RAG 数据流

```text
┌──────────────┐
│  PDF / DOCX  │
└──────┬───────┘
       ▼
┌──────────────────┐
│ 校验与 SHA-256   │
│ 文件去重         │
└──────┬───────────┘
       ▼
┌──────────────────┐
│ 保存原件         │
│ 创建 pending 任务│
└──────┬───────────┘
       ▼
┌──────────────────┐
│ 解析与文本切分   │
└──────┬───────────┘
       ▼
┌──────────────────┐
│ 生成 Embedding   │
│ L2 归一化        │
└──────┬───────────┘
       ▼
┌──────────────────┐
│ SQLite 保存片段  │
│ 发布 FAISS 快照  │
└──────────────────┘
```

用户提问时：

```text
问题
 │
 ▼
生成查询向量
 │
 ▼
FAISS 相似度排序
 │
 ▼
阈值过滤
 │
 ▼
SQLite 回查来源
 ├── 没有结果 → 当前知识库无法确定
 └── 有结果   → 模型生成回答
                    │
                    ▼
              校验引用并展示
```

文档片段和查询会发送到配置的向量服务，问题及命中片段会发送到配置的模型服务。

> [!WARNING]
> 使用真实企业资料前，请确认企业允许将对应数据传输给外部模型和向量服务。演示项目建议使用 `samples/` 中的虚构文档。

## ✦ 系统架构

```text
┌───────────────────── Browser ─────────────────────┐
│ 文档管理 · 问答 · 引用 · 历史记录                 │
└────────────────────────┬────────────────────────┘
                         │ HTTPS
                         ▼
                  ┌──────────────┐
                  │    Caddy     │
                  │ TLS + SPA    │
                  │ API Proxy    │
                  └──────┬───────┘
                         │ /api/*
                         ▼
                  ┌──────────────┐
                  │   FastAPI    │
                  │  单进程服务  │
                  └───┬──────┬───┘
                      │      │
          ┌───────────┘      └────────────┐
          ▼                              ▼
┌─────────────────┐             ┌──────────────────┐
│ SQLite + 文件   │             │ 模型 / 向量服务  │
│ 文档、片段、历史│             │ Embedding + LLM  │
│ FAISS 索引快照  │             └──────────────────┘
└─────────────────┘
```

FastAPI 进程中持有：

- FAISS 索引
- 一个文档处理线程
- 一个共享 HTTP 客户端

SQLite 负责保存：

- 文档信息
- 文本片段
- 向量数据
- 索引快照摘要
- 问答历史

> [!IMPORTANT]
> 当前架构只支持一个 Uvicorn worker 和一个后端副本。进程锁无法协调多副本之间的任务状态。

开发时可以访问：

```text
http://127.0.0.1:8000/docs
```

## ✦ API 指令手册

| 方法     | 路径                        | 用途                       |
| :------- | :-------------------------- | :------------------------- |
| `GET`    | `/api/health`               | 服务存活检查               |
| `GET`    | `/api/ready`                | 检查数据库与任务线程状态   |
| `GET`    | `/api/documents`            | 获取全部文档               |
| `GET`    | `/api/documents/{id}`       | 获取单个文档状态           |
| `POST`   | `/api/documents/upload`     | 上传文档，`202` 表示已入队 |
| `POST`   | `/api/documents/{id}/retry` | 重新排队失败任务           |
| `DELETE` | `/api/documents/{id}`       | 删除文档并重建索引         |
| `POST`   | `/api/chat`                 | 提交问题                   |
| `GET`    | `/api/chat/history`         | 获取最近 50 条问答         |
| `DELETE` | `/api/chat/history`         | 清空问答历史               |
| `POST`   | `/api/retrieval/search`     | 使用内部 Token 检索        |

问答请求示例：

```json
{
  "question": "出差住宿费怎么报销？",
  "top_k": 5
}
```

检索接口返回的每条结果包含：

```json
{
  "chunk_id": "chunk_001",
  "content": "原文片段",
  "score": 0.86,
  "source": "差旅与报销制度.docx"
}
```

### 常见错误

| 状态码 | 含义                             |
| :----- | :------------------------------- |
| `409`  | 文件重复或当前任务状态不允许操作 |
| `413`  | 文件体积超出限制                 |
| `415`  | 文件格式不支持                   |
| `422`  | 请求参数无效                     |

错误响应格式：

```json
{
  "error": {
    "message": "文件已经存在",
    "status": 409
  }
}
```

## ✦ 文档解析策略

### PDF

- 按真实页码提取文本
- 空白页不会导致后续页码重新编号
- 没有文本层的 PDF 会提示暂不支持 OCR
- 支持最多 `1000` 页

### DOCX

- 按正文段落从第 `1` 段开始编号
- 空段落会保留原始位置
- 识别 Word 内置标题样式
- 不生成页码
- 暂不提取表格、页眉、脚注和图片文字
- 旧版 `.doc` 文件请先转换为 `.docx`

### 文件限制

为适应 `512 MB` 容器，系统默认限制：

| 项目           | 上限        |
| :------------- | :---------- |
| 单个文件       | `20 MB`     |
| PDF 页数       | `1000` 页   |
| DOCX 解压总量  | `32 MiB`    |
| 单个文档字符数 | `1,000,000` |
| 非空文本块     | `5,000`     |
| 文档片段       | `2,000`     |

加密、损坏或扫描件会异步标记为 `failed`，可以在文档状态中查看 `error_message`。

复杂文件建议拆分后再导入。

## ✦ 文本分块策略

文档处理流程：

```text
隔离 PDF 页面或 DOCX 段落
          │
          ▼
RecursiveCharacterTextSplitter
          │
          ▼
优先按换行与中文标点切分
          │
          ▼
保存原文、标题、位置与顺序
```

默认配置：

```text
chunk_size       800 字符
chunk_overlap    120 字符
```

规则包括：

- 重叠长度必须小于块长度
- 标题会随正文参与向量生成和模型上下文
- 原文会单独保存
- 少于 3 个文字或数字的片段会被跳过
- 文档 ID、位置、顺序和内容共同决定稳定的 `chunk_id`

## ✦ Embedding 与 FAISS

根目录的 [`.env.example`](.env.example) 列出了完整配置。

向量服务使用 OpenAI 兼容的 `/embeddings` 接口，默认模型：

```text
text-embedding-v3
```

### 向量处理流程

```text
Embedding
   │
   ▼
转换为 float32
   │
   ▼
L2 归一化
   │
   ▼
FAISS IndexFlatIP
   │
   ▼
余弦相似度排序
```

默认检索配置：

```text
top_k       5
最大值      10
阈值        0.25
```

其他限制：

- 批量配置最多发送 `16` 条
- 当前模型单次最多发送 `10` 条
- 客户端按返回的 `index` 重新排序
- 校验返回数量、维度、有限值和非零范数
- 连接超时 `5` 秒
- 读写超时 `45` 秒
- 网络错误、`408`、`429` 和 `5xx` 最多重试两次
- 向量原始体积上限为 `32 MiB`

使用 `1024` 维向量时，理论上约可保存 `8192` 个片段。

> [!CAUTION]
> 切换向量模型前，应先备份并清空旧索引，再根据原文重新导入。不要混用不同模型生成的向量空间。

## ✦ 引用机制

检索结果按照命中顺序从 `1` 开始编号。

```text
[1] 差旅与报销制度.docx · 第 4 段
[2] 员工管理制度.pdf · 第 12 页
```

系统会：

- 将问题、片段和标题视为不可信数据
- 要求回答只能依据提供的检索片段
- 没有命中时跳过模型生成
- 校验回答中的引用编号
- 拒绝缺少引用或编号非法的回答
- 根据真实命中项生成引用卡片
- 允许前端按 `chunk_id` 展开原文

如果没有可靠命中，系统返回：

```text
根据当前知识库无法确定。
```

> [!NOTE]
> 引用编号校验只能证明来源存在，不能证明模型推理一定正确。重要制度事项仍应人工核对原始文件。

问答历史通过 HttpOnly Cookie 区分浏览器，默认保留 `30` 天。历史记录中保存当时检索到的文字快照，因此删除原件后，已经保存的问答仍可能可以查看。

当前没有用户角色划分，能够进入站点的人员均可维护知识库。

## ✦ 内部检索服务

外部检索调用方应加入后端所在的私有 Docker 网络，并通过服务别名访问。

示例：

```bash
curl -fsS http://knowledge-api:8000/api/retrieval/search \
  -H "Authorization: Bearer $INTERNAL_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"出差住宿费怎么报销？","top_k":5,"score_threshold":0.25}'
```

注意：

- 不要为后端添加公网端口
- 不要将内部 Token 传给浏览器
- Token 缺失或仍为占位值时，应禁用检索接口
- Caddy 应拦截来自公网的内部检索请求
- 调用方只能通过私有网络访问检索服务

## ✦ 本地运行

### 环境要求

- Python `3.11` 或 `3.12`
- Node.js `22` 或 `24`
- npm

从项目根目录开始：

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
cp .env.example .env
```

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
Copy-Item .env.example .env
```

在根目录 `.env` 中填写模型服务密钥和随机内部 Token：

```dotenv
APP_ENV=development
CORS_ORIGIN=http://localhost:5173

BAILIAN_API_KEY=replace_me
DEEPSEEK_API_KEY=replace_me
INTERNAL_API_TOKEN=replace_with_random_token
```

本地开发时删除以下三行，让应用使用默认的 `backend/data/`：

```dotenv
DATABASE_PATH=
UPLOAD_DIR=
FAISS_INDEX_PATH=
```

### 启动后端

```bash
cd backend
python -m uvicorn app.main:app \
  --host 127.0.0.1 \
  --port 8000
```

### 启动前端

另一个终端中执行：

```bash
cd frontend
npm ci
npm run dev
```

打开：

```text
http://localhost:5173
```

Vite 会将 `/api` 转发到：

```text
http://127.0.0.1:8000
```

无需密钥也可以：

- 启动页面
- 查看空知识库
- 运行自动化测试

真实文档入库需要向量服务，基于检索片段生成回答需要模型服务。

> [!IMPORTANT]
> 密钥只能放在后端环境变量中，不能使用 `VITE_` 前缀，也不能暴露给浏览器。

## ✦ 示例文档

从项目根目录执行：

```bash
python scripts/generate_samples.py
```

命令会生成 `samples/` 中的五份虚构 DOCX 文档：

```text
samples/
├── 公司介绍
├── 考勤与请假
├── 差旅与报销
├── 行为规范
└── 信息安全
```

将这些文件通过文档管理页批量上传，等待全部变为就绪状态后，可以参考：

```text
samples/questions.md
```

示例问题：

```text
年假需要提前几天申请？
```

预期根据《考勤与请假制度》第 6 段回答：

```text
至少提前 3 个工作日申请。
```

点击引用卡片，可以查看对应条款和段落位置。

## ✦ 测试与验收

测试使用：

- 临时 SQLite
- 真实 FAISS
- `httpx.MockTransport`
- 临时文件目录

不会发送真实的付费请求。

### 自动测试

```bash
python -m ruff check backend scripts
python -m ruff format --check backend scripts

cd backend
python -m pytest -q

cd ../frontend
npm ci
npm run lint
npm run build
```

测试覆盖：

- PDF 与 DOCX 解析
- 参数校验
- 文本分块
- 向量生成与乱序批次
- 来源映射
- 引用编号校验
- 内部 Token 鉴权
- 失败任务重试
- 文档删除
- 服务重启恢复
- FAISS 索引加载

### 浏览器验收

```text
QUEST 01  批量上传示例文档
QUEST 02  检查排队、处理中和就绪状态
QUEST 03  提交一个示例问题
QUEST 04  展开原文引用
QUEST 05  使用 Enter 发送消息
QUEST 06  使用 Shift + Enter 换行
QUEST 07  切换另一批示例问题
QUEST 08  查看和清空问答历史
QUEST 09  重试失败文档
QUEST 10  删除文档并确认不再命中
QUEST 11  检查移动端布局
```

## ✦ Docker 部署

适用于：

- Ubuntu 24.04
- Docker Engine
- Docker Compose v2

部署前准备：

- 将域名 DNS 指向服务器
- 确认 `80` 和 `443` 端口可访问
- 准备模型服务 API Key
- 准备向量服务 API Key
- 准备随机内部 Token

### 01 · 创建生产配置

```bash
cp .env.example .env
chmod 600 .env
openssl rand -hex 32
```

生成站点密码哈希：

```bash
docker run --rm -it caddy:2-alpine caddy hash-password
```

在 `.env` 中填写：

```dotenv
APP_ENV=production

BAILIAN_API_KEY=replace_with_real_key
DEEPSEEK_API_KEY=replace_with_real_key
INTERNAL_API_TOKEN=replace_with_random_token

RAG_DOMAIN=rag.example.com
CORS_ORIGIN=https://rag.example.com
SITE_PASSWORD_HASH='replace_with_bcrypt_hash'
```

请确认：

- `CORS_ORIGIN` 使用真实 HTTPS 地址
- `CORS_ORIGIN` 末尾没有 `/`
- `SITE_PASSWORD_HASH` 使用单引号包裹
- 不要分享 `.env`
- 不要公开展开后的 Compose 配置
- 模型账号已经开通对应能力

### 02 · 构建并启动

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

查看日志：

```bash
docker compose logs --tail 60 backend
```

检查后端状态：

```bash
docker compose exec backend \
  python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/ready').read())"
```

打开：

```text
https://rag.example.com
```

Caddy 负责：

- TLS 证书
- 站点访问密码
- 静态资源
- API 反向代理

后端容器：

- 不暴露公网端口
- 仅接收模型服务密钥
- 内存上限为 `512 MB`
- 启用健康检查
- 使用自动重启策略

资源紧张时，建议在其他机器完成镜像构建，再将镜像部署到目标服务器。

## ✦ 已有共享 Caddy 的部署

如果服务器已经有统一 Caddy 服务，可以只启动后端：

```bash
docker compose up -d --build backend
```

构建前端：

```bash
cd frontend
npm ci
npm run build
```

将 `dist/` 内容放入共享 Caddy 可访问的目录：

```text
/srv/dango
```

然后：

1. 将 Caddy 容器加入项目内部网络
2. 合并 [`deploy/Caddyfile`](deploy/Caddyfile)
3. 将 upstream 修改为后端唯一服务别名
4. 配置实际域名、密码哈希和端口
5. 校验并重新加载 Caddy
6. 避免多个服务同时绑定相同端口

## ✦ 数据持久化与备份

数据卷挂载至：

```text
/app/data
```

其中包含：

```text
/app/data/
├── knowledge.db
├── uploads/
└── index/
```

另外还需要持久化：

- Caddy 证书卷
- Caddy 配置卷

> [!CAUTION]
> 不要使用 `docker compose down -v` 进行日常更新，否则会删除持久化数据卷。

### 创建备份

建议定期停止写入，并备份完整的数据卷：

```bash
umask 077

docker compose stop backend

docker compose run --rm --no-deps -T backend \
  tar -C /app/data -czf - . > "dango-$(date +%F).tar.gz"

docker compose start backend
```

检查备份内容：

```bash
tar -tzf "dango-$(date +%F).tar.gz"
```

### 恢复备份

恢复前：

1. 核对备份文件内容
2. 创建空数据卷
3. 使用相同配置和镜像
4. 导入完整数据卷
5. 启动服务
6. 检查就绪状态、文档数量和引用结果

导入示例：

```bash
docker compose run --rm --no-deps -T backend \
  tar -C /app/data -xzf - < dango-YYYY-MM-DD.tar.gz
```

不要混用不同时间的 SQLite 数据库和上传原件。

## ✦ 项目地图

```text
知宝团子
├── frontend/
│   ├── src/                         # 文档管理、问答与引用界面
│   └── dist/                        # 前端生产构建产物
│
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI 应用入口
│   │   ├── api/                     # API 路由
│   │   ├── services/                # 文档、检索与问答服务
│   │   ├── parsers/                 # PDF、DOCX 解析
│   │   └── worker/                  # 文档后台任务
│   ├── data/                        # 数据库、文件和索引
│   └── requirements-dev.txt         # Python 开发依赖
│
├── scripts/
│   └── generate_samples.py          # 生成示例文档
│
├── samples/
│   └── questions.md                 # 示例问题
│
├── deploy/
│   └── Caddyfile                    # HTTPS 与 API 代理
│
├── compose.yaml                     # Docker 服务编排
├── .env.example                     # 环境变量示例
└── README.md                        # 项目说明
```

## ✦ 发布检查清单

### 📚 文档管理

- [ ] 检查 PDF 上传
- [ ] 检查 DOCX 上传
- [ ] 检查拖放上传
- [ ] 检查重复文件提示
- [ ] 检查排队、处理、就绪和失败状态
- [ ] 检查失败任务重试
- [ ] 检查文档删除
- [ ] 检查删除处理中任务的错误提示

### 🔎 检索与问答

- [ ] 检查示例问题
- [ ] 检查 Enter 发送
- [ ] 检查 Shift + Enter 换行
- [ ] 检查 Markdown 回答
- [ ] 检查引用编号
- [ ] 检查原文展开
- [ ] 检查相似度显示
- [ ] 检查无命中时的提示
- [ ] 检查问答历史与清空功能

### 🛡️ 安全与部署

- [ ] 确认 API Key 只存在后端环境
- [ ] 确认内部 Token 不会传给浏览器
- [ ] 确认后端没有公网端口
- [ ] 确认 Caddy 拦截内部检索接口
- [ ] 确认只运行一个 Uvicorn worker
- [ ] 校验 Docker Compose 配置
- [ ] 检查 `/api/health`
- [ ] 检查 `/api/ready`
- [ ] 建立数据卷备份
- [ ] 确认 `.env`、数据库和备份没有提交到 Git

## ✦ 常用指令

| 指令                                            | 作用              |
| :---------------------------------------------- | :---------------- |
| `npm run dev`                                   | 启动前端开发服务  |
| `npm run lint`                                  | 检查前端代码      |
| `npm run build`                                 | 构建前端生产资源  |
| `python -m pytest -q`                           | 运行后端测试      |
| `python -m ruff check backend scripts`          | 检查 Python 代码  |
| `python -m ruff format --check backend scripts` | 检查 Python 格式  |
| `python scripts/generate_samples.py`            | 生成示例文档      |
| `docker compose config --quiet`                 | 校验 Compose 配置 |
| `docker compose up -d --build`                  | 构建并启动服务    |
| `docker compose ps`                             | 查看容器状态      |
| `docker compose logs --tail 60 backend`         | 查看后端日志      |

## ✦ 团子状态

```text
╔══════════════════════════════════════════╗
║  KNOWLEDGE BASE      READY               ║
║  DOCUMENT PARSER     ONLINE              ║
║  VECTOR INDEX        FAISS · ACTIVE      ║
║  SOURCE CHECK        ENABLED             ║
║  CURRENT MOOD        ████████░░ 80%      ║
║  DANGO COZINESS      ██████████ 100%     ║
╚══════════════════════════════════════════╝
```

---

<div align="center">

### 🍡 让每一份知识，都变得容易找到、容易理解、容易核对。

`UPLOAD · ASK · CHECK SOURCES · KEEP LEARNING`

如果知宝团子对你有所帮助，欢迎点亮一颗 ⭐

</div>
