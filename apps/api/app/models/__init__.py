"""
SQLAlchemy database models for VKarma
"""
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean, Column, DateTime, ForeignKey, Integer, String, Text,
    BigInteger, JSON, Enum as SQLEnum, UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()


class TimestampMixin:
    """Mixin for created_at and updated_at timestamps"""
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False)


class Organization(Base, TimestampMixin):
    """Organization model for multi-tenancy"""
    __tablename__ = "organizations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    plan = Column(SQLEnum('free', 'pro', 'enterprise', name='plan_type'), default='free', nullable=False)
    billing_id = Column(String(255), nullable=True)  # Stripe customer ID
    settings = Column(JSON, default=dict, nullable=False)
    
    # Relationships
    users = relationship("User", back_populates="organization", cascade="all, delete-orphan")
    projects = relationship("Project", back_populates="organization", cascade="all, delete-orphan")
    brand_kits = relationship("BrandKit", back_populates="organization", cascade="all, delete-orphan")
    usage_records = relationship("Usage", back_populates="organization", cascade="all, delete-orphan")

    __table_args__ = (
        Index('ix_organizations_plan', 'plan'),
    )


class User(Base, TimestampMixin):
    """User model"""
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=True)  # Null for SSO users
    role = Column(SQLEnum('owner', 'admin', 'member', name='user_role'), default='member', nullable=False)
    avatar = Column(String(500), nullable=True)
    preferences = Column(JSON, default=dict, nullable=False)
    last_active_at = Column(DateTime(timezone=True), default=func.now(), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # SSO fields
    google_id = Column(String(255), nullable=True)
    microsoft_id = Column(String(255), nullable=True)
    
    # Relationships
    organization = relationship("Organization", back_populates="users")
    projects = relationship("Project", back_populates="owner")
    comments = relationship("Comment", back_populates="author")
    jobs = relationship("Job", back_populates="user")

    __table_args__ = (
        Index('ix_users_email', 'email'),
        Index('ix_users_organization_id', 'organization_id'),
        UniqueConstraint('google_id', name='uq_users_google_id'),
        UniqueConstraint('microsoft_id', name='uq_users_microsoft_id'),
    )


class Project(Base, TimestampMixin):
    """Project model for organizing decks"""
    __tablename__ = "projects"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    shared_with = Column(JSON, default=list, nullable=False)  # List of user permissions

    # Relationships
    organization = relationship("Organization", back_populates="projects")
    owner = relationship("User", back_populates="projects")
    decks = relationship("Deck", back_populates="project", cascade="all, delete-orphan")

    __table_args__ = (
        Index('ix_projects_organization_id', 'organization_id'),
        Index('ix_projects_owner_id', 'owner_id'),
    )


class Deck(Base, TimestampMixin):
    """Deck model for presentations"""
    __tablename__ = "decks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    title = Column(String(255), nullable=False)
    theme_id = Column(UUID(as_uuid=True), ForeignKey("templates.id"), nullable=True)
    brand_kit_id = Column(UUID(as_uuid=True), ForeignKey("brand_kits.id"), nullable=True)
    outline_json = Column(JSON, nullable=True)  # OutlineStructure
    slide_ast_json = Column(JSON, default=list, nullable=False)  # List of Slide AST
    share_settings = Column(JSON, default=dict, nullable=False)
    export_status = Column(JSON, default=list, nullable=False)
    version = Column(Integer, default=1, nullable=False)

    # Relationships
    project = relationship("Project", back_populates="decks")
    theme = relationship("Template", foreign_keys=[theme_id])
    brand_kit = relationship("BrandKit", foreign_keys=[brand_kit_id])
    dynamic_bindings = relationship("DynamicBinding", back_populates="deck", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="deck", cascade="all, delete-orphan")

    __table_args__ = (
        Index('ix_decks_project_id', 'project_id'),
        Index('ix_decks_theme_id', 'theme_id'),
    )


class Template(Base, TimestampMixin):
    """Template model for slide layouts"""
    __tablename__ = "templates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False)
    tokens_json = Column(JSON, nullable=False)  # DesignTokens
    layout_dsl = Column(JSON, nullable=False)  # TemplateDefinition
    preview_image_url = Column(String(500), nullable=True)
    is_public = Column(Boolean, default=True, nullable=False)
    usage_count = Column(Integer, default=0, nullable=False)

    __table_args__ = (
        Index('ix_templates_category', 'category'),
        Index('ix_templates_is_public', 'is_public'),
    )


class BrandKit(Base, TimestampMixin):
    """Brand kit model for organization styling"""
    __tablename__ = "brand_kits"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    name = Column(String(255), nullable=False)
    colors = Column(JSON, nullable=False)  # ColorPalette
    typography = Column(JSON, nullable=False)  # TypographyConfig
    logo_url = Column(String(500), nullable=True)
    spacing = Column(JSON, nullable=False)  # SpacingScale

    # Relationships
    organization = relationship("Organization", back_populates="brand_kits")

    __table_args__ = (
        Index('ix_brand_kits_organization_id', 'organization_id'),
    )


class DynamicBinding(Base, TimestampMixin):
    """Dynamic binding model for live data"""
    __tablename__ = "dynamic_bindings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    deck_id = Column(UUID(as_uuid=True), ForeignKey("decks.id"), nullable=False)
    name = Column(String(255), nullable=False)
    source_type = Column(SQLEnum('url', 'sheets', 'api', 'variable', name='source_type'), nullable=False)
    config_json = Column(JSON, nullable=False)  # Source-specific configuration
    refresh_policy = Column(JSON, nullable=False)  # RefreshPolicy
    last_fetched_at = Column(DateTime(timezone=True), nullable=True)
    error_count = Column(Integer, default=0, nullable=False)
    cached_data = Column(JSON, nullable=True)  # Cached response data
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    deck = relationship("Deck", back_populates="dynamic_bindings")

    __table_args__ = (
        Index('ix_dynamic_bindings_deck_id', 'deck_id'),
        Index('ix_dynamic_bindings_source_type', 'source_type'),
    )


class Comment(Base, TimestampMixin):
    """Comment model for collaboration"""
    __tablename__ = "comments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    deck_id = Column(UUID(as_uuid=True), ForeignKey("decks.id"), nullable=False)
    slide_id = Column(String(255), nullable=True)  # Optional slide reference
    author_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    body = Column(Text, nullable=False)
    range_json = Column(JSON, nullable=True)  # Text selection range
    resolved = Column(Boolean, default=False, nullable=False)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("comments.id"), nullable=True)  # For replies

    # Relationships
    deck = relationship("Deck", back_populates="comments")
    author = relationship("User", back_populates="comments")
    replies = relationship("Comment", remote_side=[id])

    __table_args__ = (
        Index('ix_comments_deck_id', 'deck_id'),
        Index('ix_comments_author_id', 'author_id'),
        Index('ix_comments_slide_id', 'slide_id'),
    )


class Job(Base, TimestampMixin):
    """Job model for background processing"""
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    type = Column(SQLEnum(
        'outline_generation', 'slide_generation', 'export', 'rewrite', 'ingestion',
        name='job_type'
    ), nullable=False)
    status = Column(SQLEnum(
        'pending', 'processing', 'completed', 'failed', 'cancelled',
        name='job_status'
    ), default='pending', nullable=False)
    payload = Column(JSON, nullable=False)  # Job-specific data
    result = Column(JSON, nullable=True)  # Job result data
    cost_tokens = Column(Integer, nullable=True)  # AI token cost
    error = Column(Text, nullable=True)
    progress = Column(Integer, default=0, nullable=False)  # Progress percentage
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    user = relationship("User", back_populates="jobs")

    __table_args__ = (
        Index('ix_jobs_user_id', 'user_id'),
        Index('ix_jobs_type', 'type'),
        Index('ix_jobs_status', 'status'),
        Index('ix_jobs_created_at', 'created_at'),
    )


class Usage(Base, TimestampMixin):
    """Usage tracking model for billing"""
    __tablename__ = "usage"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    period = Column(String(7), nullable=False)  # YYYY-MM format
    tokens_used = Column(Integer, default=0, nullable=False)
    slides_generated = Column(Integer, default=0, nullable=False)
    exports_created = Column(Integer, default=0, nullable=False)
    storage_used = Column(BigInteger, default=0, nullable=False)  # Bytes

    # Relationships
    organization = relationship("Organization", back_populates="usage_records")
    user = relationship("User")

    __table_args__ = (
        UniqueConstraint('organization_id', 'user_id', 'period', name='uq_usage_org_user_period'),
        Index('ix_usage_organization_id', 'organization_id'),
        Index('ix_usage_period', 'period'),
    )


class Asset(Base, TimestampMixin):
    """Asset model for file uploads"""
    __tablename__ = "assets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    uploader_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    content_type = Column(String(100), nullable=False)
    size_bytes = Column(BigInteger, nullable=False)
    storage_path = Column(String(500), nullable=False)
    public_url = Column(String(500), nullable=True)
    metadata = Column(JSON, default=dict, nullable=False)

    # Relationships
    organization = relationship("Organization")
    uploader = relationship("User")

    __table_args__ = (
        Index('ix_assets_organization_id', 'organization_id'),
        Index('ix_assets_uploader_id', 'uploader_id'),
        Index('ix_assets_content_type', 'content_type'),
    )