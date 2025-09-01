"""
Pydantic schemas for API request/response models
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


# Base schemas
class BaseResponse(BaseModel):
    """Base response model"""
    class Config:
        from_attributes = True


# Authentication schemas
class Token(BaseModel):
    """Token response"""
    access_token: str
    token_type: str
    expires_in: int
    user: "UserResponse"


class UserCreate(BaseModel):
    """User creation schema"""
    email: EmailStr
    name: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=8, max_length=100)
    organization_name: Optional[str] = Field(None, max_length=255)


class UserUpdate(BaseModel):
    """User update schema"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    avatar: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None


class UserResponse(BaseResponse):
    """User response schema"""
    id: UUID
    email: str
    name: str
    role: str
    avatar: Optional[str] = None
    preferences: Dict[str, Any]
    last_active_at: datetime
    is_active: bool
    organization_id: UUID
    created_at: datetime


# Organization schemas
class OrganizationCreate(BaseModel):
    """Organization creation schema"""
    name: str = Field(..., min_length=1, max_length=255)
    plan: str = Field(default="free", regex="^(free|pro|enterprise)$")


class OrganizationUpdate(BaseModel):
    """Organization update schema"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    settings: Optional[Dict[str, Any]] = None


class OrganizationResponse(BaseResponse):
    """Organization response schema"""
    id: UUID
    name: str
    plan: str
    billing_id: Optional[str] = None
    settings: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


# Project schemas
class ProjectCreate(BaseModel):
    """Project creation schema"""
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None


class ProjectUpdate(BaseModel):
    """Project update schema"""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    shared_with: Optional[List[Dict[str, Any]]] = None


class ProjectResponse(BaseResponse):
    """Project response schema"""
    id: UUID
    title: str
    description: Optional[str] = None
    owner_id: UUID
    shared_with: List[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime


# Deck schemas
class DeckCreate(BaseModel):
    """Deck creation schema"""
    title: str = Field(..., min_length=1, max_length=255)
    project_id: UUID
    theme_id: Optional[UUID] = None
    brand_kit_id: Optional[UUID] = None


class DeckUpdate(BaseModel):
    """Deck update schema"""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    theme_id: Optional[UUID] = None
    brand_kit_id: Optional[UUID] = None
    outline_json: Optional[Dict[str, Any]] = None
    slide_ast_json: Optional[List[Dict[str, Any]]] = None
    share_settings: Optional[Dict[str, Any]] = None


class DeckResponse(BaseResponse):
    """Deck response schema"""
    id: UUID
    title: str
    project_id: UUID
    theme_id: Optional[UUID] = None
    brand_kit_id: Optional[UUID] = None
    outline_json: Optional[Dict[str, Any]] = None
    slide_ast_json: List[Dict[str, Any]]
    share_settings: Dict[str, Any]
    export_status: List[Dict[str, Any]]
    version: int
    created_at: datetime
    updated_at: datetime


# Template schemas
class TemplateCreate(BaseModel):
    """Template creation schema"""
    name: str = Field(..., min_length=1, max_length=255)
    category: str = Field(..., min_length=1, max_length=100)
    tokens_json: Dict[str, Any]
    layout_dsl: Dict[str, Any]
    preview_image_url: Optional[str] = None
    is_public: bool = True


class TemplateUpdate(BaseModel):
    """Template update schema"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    category: Optional[str] = Field(None, min_length=1, max_length=100)
    tokens_json: Optional[Dict[str, Any]] = None
    layout_dsl: Optional[Dict[str, Any]] = None
    preview_image_url: Optional[str] = None
    is_public: Optional[bool] = None


class TemplateResponse(BaseResponse):
    """Template response schema"""
    id: UUID
    name: str
    category: str
    tokens_json: Dict[str, Any]
    layout_dsl: Dict[str, Any]
    preview_image_url: Optional[str] = None
    is_public: bool
    usage_count: int
    created_at: datetime
    updated_at: datetime


# Brand Kit schemas
class BrandKitCreate(BaseModel):
    """Brand kit creation schema"""
    name: str = Field(..., min_length=1, max_length=255)
    colors: Dict[str, Any]
    typography: Dict[str, Any]
    spacing: Dict[str, Any]
    logo_url: Optional[str] = None


class BrandKitUpdate(BaseModel):
    """Brand kit update schema"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    colors: Optional[Dict[str, Any]] = None
    typography: Optional[Dict[str, Any]] = None
    spacing: Optional[Dict[str, Any]] = None
    logo_url: Optional[str] = None


class BrandKitResponse(BaseResponse):
    """Brand kit response schema"""
    id: UUID
    name: str
    colors: Dict[str, Any]
    typography: Dict[str, Any]
    spacing: Dict[str, Any]
    logo_url: Optional[str] = None
    organization_id: UUID
    created_at: datetime
    updated_at: datetime


# Dynamic binding schemas
class DynamicBindingCreate(BaseModel):
    """Dynamic binding creation schema"""
    deck_id: UUID
    name: str = Field(..., min_length=1, max_length=255)
    source_type: str = Field(..., regex="^(url|sheets|api|variable)$")
    config_json: Dict[str, Any]
    refresh_policy: Dict[str, Any]


class DynamicBindingUpdate(BaseModel):
    """Dynamic binding update schema"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    config_json: Optional[Dict[str, Any]] = None
    refresh_policy: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class DynamicBindingResponse(BaseResponse):
    """Dynamic binding response schema"""
    id: UUID
    deck_id: UUID
    name: str
    source_type: str
    config_json: Dict[str, Any]
    refresh_policy: Dict[str, Any]
    last_fetched_at: Optional[datetime] = None
    error_count: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


# Comment schemas
class CommentCreate(BaseModel):
    """Comment creation schema"""
    deck_id: UUID
    slide_id: Optional[str] = None
    body: str = Field(..., min_length=1)
    range_json: Optional[Dict[str, Any]] = None
    parent_id: Optional[UUID] = None


class CommentUpdate(BaseModel):
    """Comment update schema"""
    body: Optional[str] = Field(None, min_length=1)
    resolved: Optional[bool] = None


class CommentResponse(BaseResponse):
    """Comment response schema"""
    id: UUID
    deck_id: UUID
    slide_id: Optional[str] = None
    author_id: UUID
    body: str
    range_json: Optional[Dict[str, Any]] = None
    resolved: bool
    parent_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime


# AI Generation schemas
class OutlineGenerationRequest(BaseModel):
    """Outline generation request"""
    source: str  # Topic text or ingest_id
    audience: Optional[str] = None
    tone: Optional[str] = Field(None, regex="^(professional|casual|academic|creative)$")
    slide_count: Optional[int] = Field(None, ge=1, le=100)
    language: str = Field(default="en", min_length=2, max_length=5)


class SlideGenerationRequest(BaseModel):
    """Slide generation request"""
    outline: Dict[str, Any]  # OutlineStructure
    template_id: Optional[UUID] = None
    brand_kit_id: Optional[UUID] = None


class RewriteSlideRequest(BaseModel):
    """Slide rewrite request"""
    deck_id: UUID
    slide_id: str
    instruction: str = Field(..., min_length=1, max_length=500)


# Job schemas
class JobResponse(BaseResponse):
    """Job response schema"""
    id: UUID
    type: str
    status: str
    progress: int
    result: Optional[Dict[str, Any]] = None
    cost_tokens: Optional[int] = None
    error: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


# Export schemas
class ExportRequest(BaseModel):
    """Export request schema"""
    format: str = Field(..., regex="^(pptx|pdf|mindmap)$")
    options: Optional[Dict[str, Any]] = None


# File upload schemas
class FileUploadResponse(BaseResponse):
    """File upload response"""
    id: UUID
    filename: str
    original_filename: str
    content_type: str
    size_bytes: int
    public_url: Optional[str] = None


# File management schemas (enhanced)
class FileUploadResponseEnhanced(BaseResponse):
    """Enhanced file upload response schema"""
    file_path: str
    storage_url: str
    cdn_urls: Dict[str, Any]
    content_type: str
    size: int
    metadata: Dict[str, Any]


class FileInfoResponse(BaseResponse):
    """File info response schema"""
    file_path: str
    storage_metadata: Dict[str, Any]
    cdn_cache: Dict[str, Any]
    optimized_urls: Dict[str, Any]
    exists: bool


# Billing schemas
class SubscriptionCreate(BaseModel):
    """Subscription creation schema"""
    price_id: str = Field(..., description="Stripe price ID")
    trial_days: Optional[int] = Field(None, description="Trial period in days")


class SubscriptionUpdate(BaseModel):
    """Subscription update schema"""
    price_id: str = Field(..., description="New Stripe price ID")
    prorate: bool = Field(True, description="Whether to prorate the change")


class BillingResponse(BaseResponse):
    """Billing information response"""
    plan: str
    customer_id: Optional[str] = None
    subscription: Optional[Dict[str, Any]] = None
    upcoming_invoice: Optional[Dict[str, Any]] = None
    status: str


# Pagination schemas
class PaginationParams(BaseModel):
    """Pagination parameters"""
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)


class PaginatedResponse(BaseModel):
    """Paginated response wrapper"""
    items: List[Any]
    total: int
    page: int
    limit: int
    pages: int


# Error schemas
class ErrorResponse(BaseModel):
    """Error response schema"""
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None


# Update forward references
Token.model_rebuild()