"""Environment-backed limits; credentials never appear in repr or browser config."""
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    mode: Literal["configured", "fixture"] = "configured"
    groq_api_key: str = Field(default="", repr=False)
    exa_api_key: str = Field(default="", repr=False)
    clerk_issuer: str = ''
    clerk_audience: str = ''
    supabase_url: str = ""
    supabase_publishable_key: str = Field(default="", repr=False)
    supabase_secret_key: str = Field(default="", repr=False)
    groq_model: str = "openai/gpt-oss-20b"
    enable_embeddings: bool = False
    embedding_model: Literal["BAAI/bge-small-en-v1.5"] = "BAAI/bge-small-en-v1.5"
    embedding_cache_dir: str = ".cache/fastembed"
    embedding_threads: int = Field(default=2, ge=1, le=8)
    embedding_local_files_only: bool = True
    embedding_timeout_seconds: float = Field(default=20, ge=0.1, le=60)
    embedding_memory_mb: int = Field(default=1536, ge=512, le=4096)
    embedding_cpu_seconds: int = Field(default=15, ge=1, le=60)
    max_tool_steps: int = Field(default=18, ge=1, le=60)
    max_provider_calls: int = Field(default=10, ge=1, le=30)
    max_retries: int = Field(default=1, ge=0, le=3)
    max_elapsed_seconds: float = Field(default=120, ge=1, le=600)
    http_timeout_seconds: float = Field(default=25, ge=0.1, le=120)
    http_connect_timeout_seconds: float = Field(default=10, ge=0.1, le=120)
    http_read_timeout_seconds: float = Field(default=10, ge=0.1, le=120)
    max_download_bytes: int = Field(default=30 * 1024 * 1024, ge=1024, le=100 * 1024 * 1024)
    max_page_bytes: int = Field(default=2 * 1024 * 1024, ge=1024, le=10 * 1024 * 1024)
    max_redirects: int = Field(default=5, ge=0, le=10)
    max_pdf_pages: int = Field(default=1000, ge=1, le=3000)
    max_pdf_text_chars: int = Field(default=400_000, ge=1000, le=2_000_000)
    exa_num_results: int = Field(default=8, ge=1, le=20)
    report_freshness_hours: int = Field(default=168, ge=1, le=8760)
    latest_freshness_hours: int = Field(default=6, ge=1, le=72)
    unresolved_retry_seconds: int = Field(default=120, ge=0, le=600)
    max_concurrent_tasks: int = Field(default=4, ge=1, le=50)
    max_tasks: int = Field(default=200, ge=1, le=10000)
    task_ttl_seconds: int = Field(default=3600, ge=10, le=86400)
    environment: Literal['development', 'production'] = 'development'
    max_queued_tasks: int = Field(default=8, ge=0, le=100)
    queue_wait_seconds: float = Field(default=10, ge=0.1, le=60)
    history_timeout_seconds: float = Field(default=5, ge=0.1, le=10)
    searches_per_user_hour: int = Field(default=20, ge=1, le=1000)
    searches_per_hour: int = Field(default=120, ge=1, le=10000)
    max_concurrent_deliveries: int = Field(default=2, ge=1, le=8)
    delivery_timeout_seconds: float = Field(default=40, ge=1, le=120)
    max_concurrent_parsers: int = Field(default=2, ge=1, le=4)
    parser_timeout_seconds: float = Field(default=90, ge=0.1, le=120)
    parser_memory_mb: int = Field(default=768, ge=128, le=2048)
    parser_cpu_seconds: int = Field(default=60, ge=1, le=120)
    tesseract_executable: str = ""
    tesseract_data_dir: str = ""
    max_pdf_raw_text_chars: int = Field(default=8_000_000, ge=1000, le=30_000_000)
    max_concurrent_browsers: int = Field(default=1, ge=1, le=2)
    browser_timeout_seconds: float = Field(default=25, ge=0.1, le=30)
    browser_memory_mb: int = Field(default=1024, ge=256, le=2048)
    browser_cpu_seconds: int = Field(default=30, ge=1, le=60)
    max_concurrent_provider_calls: int = Field(default=4, ge=1, le=8)
    provider_calls_per_minute: int = Field(default=60, ge=1, le=600)
    provider_calls_per_hour: int = Field(default=600, ge=1, le=10000)
    readiness_timeout_seconds: float = Field(default=2, ge=0.1, le=3)
    readiness_cache_seconds: float = Field(default=15, ge=1, le=60)
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]


def secret_value(value: str | SecretStr) -> str:
    return value.get_secret_value() if isinstance(value, SecretStr) else str(value)
