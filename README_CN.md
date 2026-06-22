[English](README.md) | 中文版

# AI 服饰规格设计图（Tech Pack）高保真翻译方案

一个专为服装及时尚行业打造的工业级、高保真技术包（Tech Pack）翻译平台。本系统能够在完全保留原始复杂排版格式的基础上，进行服装专业术语翻译；同时采用视觉大语言模型（VLM）智能提取并翻译设计图纸内部的标注，并优化超长技术规格表格样式，避免遮挡，生成高保真双语 PDF。

![系统面板](docs/images/screenshot_dashboard.png)

---

## 核心功能

- **高保真排版重建**：集成 **MinerU** 文档解析引擎，对复杂 PDF 进行精准的版面分析和 OCR 识别，并提取为结构化的 Markdown、HTML 及 JSON 定位数据，保证译后排版不乱。
- **服装行业术语级翻译**：调用先进的大语言模型（如 SiliconFlow 托管的 **Qwen3-32B**），配合内置服装纺织行业术语集，实现地道、专业的行话翻译。
- **设计图纸文字 VLM 智能翻译**：利用 **Qwen3-VL-8B-Instruct** 视觉大模型，识别并提取设计图（如车缝工艺、口袋标注等）中的图像文字，进行智能翻译，并在生成的 PDF 中以并排的交互式双语图例卡（Legend Card）进行展示。
- **表格自动适配与防重叠**：精心设计的打印级 CSS 样式表，自动缩减超长技术规格表字号至 `4.5pt`，并紧凑化行高与单元格内边距，确保超大规格表完美贴合排版包络线，绝不遮挡或溢出设计图纸。
- **双语对照交互阅读器**：采用 **Next.js** 和 **React-PDF** 构建，提供平滑的分页导航、版面定位以及 PDF 下载功能。
- **安全对象存储与鉴权**：整合 **MinIO** 对象存储和 **Supabase**，实现安全的用户身份认证及文档生命周期管理。

![交互式 PDF 阅读器](docs/images/screenshot_viewer.png)

---

## 系统架构

```mermaid
graph TD
    User([用户浏览器]) -->|上传 PDF/图片| Frontend[Next.js 前端]
    Frontend -->|API 请求| Nginx[Nginx 反向代理]
    Nginx -->|路由 /| FrontendContainer[前端容器]
    Nginx -->|路由 /api| BackendContainer[FastAPI 后端容器]
    BackendContainer -->|存储原始/翻译文件| MinIO[MinIO 对象存储]
    BackendContainer -->|排版抽取| MinerU[MinerU PDF 解析引擎]
    BackendContainer -->|文本翻译| LLM[Qwen3-32B 文本大模型]
    BackendContainer -->|图内文字翻译| VLM[Qwen3-VL 视觉大模型]
    BackendContainer -->|PDF 合成重绘| WeasyPrint[WeasyPrint / Headless Chrome]
    BackendContainer -->|任务状态与认证| Supabase[(Supabase 数据库/鉴权)]
```

---

## 公有云一键部署 (Docker Compose)

系统已完成全量容器化改造。为了确保在国内云服务器上也能极速拉取并成功构建，Docker 配置文件中已内置配置国内常用镜像源（包含 DaoCloud 容器镜像源、清华大学 Debian/PyPI 源以及淘宝 npmmirror 镜像源）。

### 部署前提条件
- 安装 Docker & Docker Compose (v2.0+)
- 公网 IP 或已解析域名
- SiliconFlow API Key (用于文本翻译与图内文字 VLM 翻译)
- MinerU API Key (用于 PDF 格式和图片高保真抽取)
- Supabase 项目账号 (用于用户登录验证)

### 1. 配置环境变量
在项目根目录下创建 `.env` 文件：

```env
BACKEND_PORT=7080
FRONTEND_PORT=8080

# 大模型 API 配置 (SiliconFlow 平台 Qwen3-32B 与 Qwen3-VL)
API_KEY=你的_siliconflow_api_key
LLM_URL=https://api.siliconflow.cn/v1/chat/completions
LLM_MODEL=Qwen/Qwen3-32B

# MinerU.net 接口配置
Mineru_KEY=你的_mineru_api_key

# MinIO 本地对象存储配置
MINIO_ENDPOINT=localhost
MINIO_PORT=9000
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin
MINIO_BUCKET_NAME=pdf-translation

# Supabase 云端鉴权配置
VITE_SUPABASE_URL=你的_supabase_url
VITE_SUPABASE_ANON_KEY=你的_supabase_anon_key
VITE_SUPABASE_SERVICE_ROLE_KEY=你的_supabase_service_role_key
```

### 2. 使用 Docker Compose 一键启动
在项目根目录下执行以下命令，即可在后台自动构建并运行所有服务（Nginx、前端、后端、MinIO）：

```bash
docker-compose up --build -d
```

启动完成后：
- **Web 应用前端**：访问 `http://你的服务器IP/`（默认绑定 80 端口）
- **MinIO 后台管理**：访问 `http://你的服务器IP:9001/`
- **FastAPI 接口文档**：访问 `http://你的服务器IP/docs`

---

## 本地开发调试指南

### 后端服务 (FastAPI)
1. 初始化 Python 虚拟环境并安装依赖：
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate  # Windows 用户: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. 启动本地开发后端：
   ```bash
   python -m app.main
   ```

### 前端服务 (Next.js)
1. 安装前端 Node 依赖包：
   ```bash
   cd frontend
   npm install --legacy-peer-deps
   ```
2. 运行本地前端开发服务器：
   ```bash
   npm run dev
   ```

---

## 开源许可协议

本项目基于 MIT 许可协议开源，详情请参阅 [LICENSE](LICENSE)。
