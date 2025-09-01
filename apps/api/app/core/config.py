"""
Application configuration settings using Pydantic Settings
"""
from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # Application
    ENVIRONMENT: str = Field(default="development", description="Environment name")
    DEBUG: bool = Field(default=False, description="Debug mode")
    SECRET_KEY: str = Field(description="Secret key for JWT")
    
    # Database
    DATABASE_URL: str = Field(description="PostgreSQL database URL")
    DATABASE_POOL_SIZE: int = Field(default=10, description="Database connection pool size")
    DATABASE_MAX_OVERFLOW: int = Field(default=20, description="Database max overflow connections")
    
    # Redis
    REDIS_URL: str = Field(description="Redis connection URL")
    REDIS_DB: int = Field(default=0, description="Redis database number")
    
    # Authentication
    JWT_SECRET: str = Field(description="JWT secret key")
    JWT_ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    JWT_EXPIRATION_HOURS: int = Field(default=24, description="JWT expiration in hours")
    
    # OAuth
    GOOGLE_CLIENT_ID: Optional[str] = Field(default=None, description="Google OAuth client ID")
    GOOGLE_CLIENT_SECRET: Optional[str] = Field(default=None, description="Google OAuth client secret")
    MICROSOFT_CLIENT_ID: Optional[str] = Field(default=None, description="Microsoft OAuth client ID")
    MICROSOFT_CLIENT_SECRET: Optional[str] = Field(default=None, description="Microsoft OAuth client secret")
    
    # URLs
    FRONTEND_URL: str = Field(default="http://localhost:3000", description="Frontend URL")
    API_URL: str = Field(default="http://localhost:8000", description="API URL")
    
    # Object Storage
    MINIO_ENDPOINT: str = Field(description="MinIO endpoint")
    MINIO_ACCESS_KEY: str = Field(description="MinIO access key")
    MINIO_SECRET_KEY: str = Field(description="MinIO secret key")
    MINIO_BUCKET_NAME: str = Field(default="vkarma-uploads", description="MinIO bucket name")
    MINIO_SECURE: bool = Field(default=False, description="Use HTTPS for MinIO")
    
    # AWS S3 (Production)
    AWS_ACCESS_KEY_ID: Optional[str] = Field(default=None, description="AWS access key ID")
    AWS_SECRET_ACCESS_KEY: Optional[str] = Field(default=None, description="AWS secret access key")
    AWS_REGION: str = Field(default="us-east-1", description="AWS region")
    S3_BUCKET_NAME: Optional[str] = Field(default=None, description="S3 bucket name")
    
    # Google Cloud Storage (Production)
    GCS_BUCKET_NAME: Optional[str] = Field(default=None, description="GCS bucket name")
    GCS_CREDENTIALS_PATH: Optional[str] = Field(default=None, description="Path to GCS service account credentials")
    GCS_PRIVATE_BUCKET: bool = Field(default=False, description="Whether GCS bucket is private")
    
    # CDN
    CDN_URL: Optional[str] = Field(default=None, description="CDN URL")
    CDN_CACHE_TTL: int = Field(default=86400, description="CDN cache TTL in seconds")
    
    # AI Services
    OPENAI_API_KEY: Optional[str] = Field(default=None, description="OpenAI API key")
    GOOGLE_AI_API_KEY: Optional[str] = Field(default=None, description="Google AI API key")
    ANTHROPIC_API_KEY: Optional[str] = Field(default=None, description="Anthropic API key")
    
    # Email
    SMTP_HOST: str = Field(default="localhost", description="SMTP host")
    SMTP_PORT: int = Field(default=1025, description="SMTP port")
    SMTP_USER: str = Field(default="", description="SMTP username")
    SMTP_PASSWORD: str = Field(default="", description="SMTP password")
    SMTP_FROM_EMAIL: str = Field(default="noreply@vkarma.ai", description="From email address")
    SMTP_FROM_NAME: str = Field(default="VKarma", description="From name")
    
    # Stripe
    STRIPE_SECRET_KEY: Optional[str] = Field(default=None, description="Stripe secret key")
    STRIPE_PUBLISHABLE_KEY: Optional[str] = Field(default=None, description="Stripe publishable key")
    STRIPE_WEBHOOK_SECRET: Optional[str] = Field(default=None, description="Stripe webhook secret")
    
    # Feature Flags
    FEATURE_DYNAMIC_ELEMENTS: bool = Field(default=True, description="Enable dynamic elements")
    FEATURE_REAL_TIME_COLLABORATION: bool = Field(default=True, description="Enable real-time collaboration")
    FEATURE_AI_GENERATION: bool = Field(default=True, description="Enable AI generation")
    FEATURE_MIND_MAP_EXPORT: bool = Field(default=True, description="Enable mind map export")
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = Field(default=100, description="Rate limit per minute")
    RATE_LIMIT_AI_REQUESTS_PER_HOUR: int = Field(default=50, description="AI requests rate limit per hour")
    
    # Usage Limits
    FREE_TIER_SLIDES_PER_MONTH: int = Field(default=100, description="Free tier slides per month")
    FREE_TIER_EXPORTS_PER_MONTH: int = Field(default=20, description="Free tier exports per month")
    FREE_TIER_STORAGE_MB: int = Field(default=500, description="Free tier storage in MB")
    
    # Security
    CORS_ORIGINS: str = Field(default="http://localhost:3000,http://localhost:3001", description="CORS origins")
    ALLOWED_HOSTS: str = Field(default="localhost,127.0.0.1", description="Allowed hosts")
    SECURE_COOKIES: bool = Field(default=False, description="Use secure cookies")
    
    # Monitoring
    SENTRY_DSN: Optional[str] = Field(default=None, description="Sentry DSN")
    DATADOG_API_KEY: Optional[str] = Field(default=None, description="Datadog API key")
    LOG_LEVEL: str = Field(default="info", description="Log level")


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings"""
    return Settings()