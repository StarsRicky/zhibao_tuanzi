from pathlib import Path

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "backend/data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    app_env: str = "development"
    app_port: int = Field(8000, ge=1, le=65535)
    database_path: Path = DATA / "knowledge.db"
    upload_dir: Path = DATA / "uploads"
    faiss_index_path: Path = DATA / "index/knowledge.faiss"
    bailian_api_key: SecretStr = SecretStr("")
    bailian_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    bailian_embedding_model: str = "text-embedding-v3"
    deepseek_api_key: SecretStr = SecretStr("")
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    internal_api_token: SecretStr = SecretStr("")
    chunk_size: int = Field(800, ge=32, le=2000)
    chunk_overlap: int = Field(120, ge=0)
    embedding_batch_size: int = Field(10, ge=1, le=64)
    retrieval_top_k: int = Field(5, ge=1, le=10)
    retrieval_score_threshold: float = Field(0.25, ge=-1, le=1)
    max_upload_mb: int = Field(20, ge=1, le=50)
    cors_origin: str = "http://localhost:5173"

    @model_validator(mode="after")
    def validate_overlap(self):
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP 必须小于 CHUNK_SIZE")
        return self


class Problem(Exception):
    def __init__(self, message: str, status=400):
        self.status = status
        self.message = message
        super().__init__(message)
