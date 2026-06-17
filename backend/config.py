"""
config.py
Loads all settings from environment variables / .env file.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    # AWS
    aws_access_key_id: str = os.getenv("AWS_ACCESS_KEY_ID")
    aws_secret_access_key: str = os.getenv("AWS_SECRET_ACCESS_KEY")
    aws_region: str = os.getenv("AWS_REGION")
    aws_bucket_name: str = os.getenv("AWS_BUCKET_NAME")
    aws_folder_prefix: str = os.getenv("AWS_FOLDER_PREFIX")   # must end with /

    # Server
    port: int = 8000

    # CORS  (comma-separated string → split in main.py)
    allowed_origins: str = "http://localhost:3000,http://localhost:5500,http://127.0.0.1:5500,http://s3-storage-srk.s3-website.eu-north-1.amazonaws.com"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance — import this everywhere."""
    return Settings()
