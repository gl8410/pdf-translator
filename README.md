English | [中文版](README_CN.md)

# AI-Powered Garment Tech Pack Translation Solution

An enterprise-grade, high-fidelity translation platform designed specifically for the clothing and fashion industry. This system translates garment technical packages (Tech Packs), specs, and design drawings while preserving complex layouts, translating annotations inside images using Vision-Language Models (VLM), and auto-fitting large tables to prevent overlaps.

![Dashboard](docs/images/screenshot_dashboard.png)

---

## Key Features

- **High-Fidelity Layout Reconstruction**: Utilizes **MinerU** to perform layout analysis and OCR on complex PDFs, converting them into structured Markdown, HTML, and JSON representations while preserving positioning.
- **Industry-Specific LLM Translation**: Uses state-of-the-art LLMs (e.g., **Qwen3-32B** on SiliconFlow) tuned with apparel and textile terminology to perform accurate, natural translations.
- **VLM Image Text Translation**: Leverages **Qwen3-VL-8B-Instruct** VLM to scan annotations and drawings within images (like seam descriptions or pocket callouts), translates them, and renders interactive side-by-side translation legend cards.
- **Table Auto-Fitting & Formatting**: Advanced print-style CSS optimizing cell padding, line heights, and compact font sizes (4.5pt) to ensure massive technical data tables fit perfectly within absolute boundary boxes without overlapping diagrams.
- **Interactive Side-by-Side Viewer**: Built with **Next.js** and **React-PDF**, offering smooth page navigation, layout alignment, and direct PDF downloads.
- **Secure Storage & Auth**: Integrated with **MinIO** object storage and **Supabase** for secure user authentication and file lifecycle management.

![Interactive PDF Viewer](docs/images/screenshot_viewer.png)

---

## System Architecture

```mermaid
graph TD
    User([User Browser]) -->|Upload PDF/Image| Frontend[Next.js Frontend]
    Frontend -->|API Request| Nginx[Nginx Reverse Proxy]
    Nginx -->|Route /| FrontendContainer[Frontend Service]
    Nginx -->|Route /api| BackendContainer[FastAPI Backend]
    BackendContainer -->|Store Original/Result| MinIO[MinIO Object Storage]
    BackendContainer -->|Layout Parsing| MinerU[MinerU PDF Engine]
    BackendContainer -->|Text Translation| LLM[Qwen3-32B Text LLM]
    BackendContainer -->|Image Text Translation| VLM[Qwen3-VL Vision LLM]
    BackendContainer -->|Recompile PDF| WeasyPrint[WeasyPrint / Chrome PDF Engine]
    BackendContainer -->|Task State & Auth| Supabase[(Supabase Db/Auth)]
```

---

## Production Deployment (Public Cloud)

The application is fully containerized and configured for easy deployment in China or globally. Chinese domestic registry mirrors (DaoCloud, Tsinghua, and npmmirror) are pre-configured in the Dockerfiles for fast builds.

### Prerequisites
- Docker & Docker Compose (v2.0+)
- Domain or Public IP address
- SiliconFlow API Key (for LLM and VLM translation)
- MinerU API Key (for PDF layout extraction)
- Supabase project (for user authentication)

### 1. Configure Environment Variables
Create a `.env` file in the project root:

```env
BACKEND_PORT=7080
FRONTEND_PORT=8080

# SiliconFlow API (Qwen3-32B & Qwen3-VL)
API_KEY=your_siliconflow_api_key
LLM_URL=https://api.siliconflow.cn/v1/chat/completions
LLM_MODEL=Qwen/Qwen3-32B

# MinerU.net API configuration
Mineru_KEY=your_mineru_api_key

# MinIO Storage Settings
MINIO_ENDPOINT=localhost
MINIO_PORT=9000
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin
MINIO_BUCKET_NAME=pdf-translation

# Supabase Auth Settings
VITE_SUPABASE_URL=your_supabase_project_url
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
VITE_SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key
```

### 2. Run with Docker Compose
To build and start all services (Nginx, Frontend, Backend, MinIO) in the background:

```bash
docker-compose up --build -d
```

Once running:
- **Web App**: Accessible on port `80` (e.g. `http://your-server-ip/`)
- **MinIO Console**: Accessible on `http://your-server-ip:9001/`
- **FastAPI API Docs**: Accessible on `http://your-server-ip/docs`

---

## Local Development Setup

### Backend (FastAPI)
1. Initialize python virtual environment:
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Start the backend server:
   ```bash
   python -m app.main
   ```

### Frontend (Next.js)
1. Install dependencies:
   ```bash
   cd frontend
   npm install --legacy-peer-deps
   ```
2. Start Next.js development server:
   ```bash
   npm run dev
   ```

---

## License

Distributed under the MIT License. See [LICENSE](LICENSE) for more information.
