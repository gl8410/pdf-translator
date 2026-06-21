import os
from dotenv import load_dotenv

# Load environment variables from .env if it exists
load_dotenv()

class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "PDF_Translator")
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
    
    # Ports
    BACKEND_PORT: int = int(os.getenv("BACKEND_PORT", "7080"))
    
    # LLM Settings (SiliconFlow)
    API_KEY: str = os.getenv("API_KEY", "")
    LLM_URL: str = os.getenv("LLM_URL", "https://api.siliconflow.cn/v1/chat/completions")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "Qwen/Qwen3-32B")
    
    # MinerU Settings
    MINERU_KEY: str = os.getenv("Mineru_KEY", os.getenv("MINERU_KEY", ""))
    MINERU_URL: str = "https://mineru.net/api/v4"
    
    # MinIO Settings
    MINIO_ENDPOINT: str = os.getenv("MINIO_ENDPOINT", "localhost")
    MINIO_PORT: int = int(os.getenv("MINIO_PORT", "9000"))
    MINIO_ROOT_USER: str = os.getenv("MINIO_ROOT_USER", "minioadmin")
    MINIO_ROOT_PASSWORD: str = os.getenv("MINIO_ROOT_PASSWORD", "minioadmin")
    MINIO_BUCKET_NAME: str = os.getenv("MINIO_BUCKET_NAME", "pdf-translation")
    
    # Supabase Settings (Used for Auth Verification)
    SUPABASE_URL: str = os.getenv("VITE_SUPABASE_URL", "")
    SUPABASE_ANON_KEY: str = os.getenv("VITE_SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("VITE_SUPABASE_SERVICE_ROLE_KEY", "")
    
    # Database URL
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./translation.db")

settings = Settings()
