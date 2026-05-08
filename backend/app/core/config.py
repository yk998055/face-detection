from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "Face Detection API"
    app_version: str = "1.0.0"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://faceuser:facepass@db:5432/facedb"
    database_url_sync: str = "postgresql://faceuser:facepass@db:5432/facedb"

    # CORS
    allowed_origins: list[str] = ["http://localhost:3000", "http://frontend:80"]

    # Streaming
    frame_rate: int = 15          # target FPS for processed output
    jpeg_quality: int = 80        # JPEG compression quality (1-95)
    max_frame_dimension: int = 1280  # resize if larger

    # Face detection
    face_detection_model: str = "hog"   # "hog" (fast) or "cnn" (accurate, needs GPU)
    detection_upsample: int = 1          # upsample count for small faces

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
