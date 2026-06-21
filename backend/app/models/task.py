import uuid
from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel

class Task(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: str = Field(index=True)
    filename: str
    source_lang: str = Field(default="auto")
    target_lang: str
    status: str = Field(default="PENDING")  # PENDING, CONVERTING, MINERU_PARSING, TRANSLATING, GENERATING_PDF, COMPLETED, FAILED
    progress: float = Field(default=0.0)
    error_message: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    raw_file_key: str
    translated_pdf_key: Optional[str] = Field(default=None)
    translated_md_key: Optional[str] = Field(default=None)
    translated_json_key: Optional[str] = Field(default=None)
    pages_count: int = Field(default=1)
    
    # Detailed log processing stages
    stage: str = Field(default="file uploaded")  # file uploaded -> file parsed -> file translated -> file re-render -> file completed
    status_detail: Optional[str] = Field(default="文件已成功上传至存储，等待转换...")
    estimated_time_remaining: Optional[str] = Field(default="120s")
