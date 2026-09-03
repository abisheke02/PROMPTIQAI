"""
Pydantic schemas for Tenant CRUD operations.
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class TenantCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    slug: str = Field(..., min_length=2, max_length=50, pattern=r'^[a-z0-9-]+$')
    domain: str = ''
    logo_url: str = ''
    primary_color: str = '#6366f1'
    plan: str = Field(default='free', pattern=r'^(free|pro|enterprise)$')
    max_users: int = Field(default=10, ge=1, le=10000)
    max_documents: int = Field(default=1000, ge=10, le=1000000)
    max_queries_per_day: int = Field(default=500, ge=10, le=100000)
    settings: dict = {}


class TenantUpdate(BaseModel):
    name: Optional[str] = None
    domain: Optional[str] = None
    logo_url: Optional[str] = None
    primary_color: Optional[str] = None
    plan: Optional[str] = None
    max_users: Optional[int] = None
    max_documents: Optional[int] = None
    max_queries_per_day: Optional[int] = None
    is_active: Optional[bool] = None
    settings: Optional[dict] = None


class TenantResponse(BaseModel):
    id: int
    name: str
    slug: str
    domain: str = ''
    logo_url: str = ''
    primary_color: str = '#6366f1'
    plan: str = 'free'
    max_users: int = 10
    max_documents: int = 1000
    max_queries_per_day: int = 500
    is_active: bool = True
    created_at: Optional[datetime] = None
    settings: dict = {}


class TenantMemberCreate(BaseModel):
    user_id: int
    role: str = Field(default='member', pattern=r'^(owner|admin|member|viewer)$')


class TenantMemberResponse(BaseModel):
    id: Optional[int] = None
    user_id: int
    tenant_id: Optional[int] = None
    role: str
    email: Optional[str] = None
    user_role: Optional[str] = None
    joined_at: Optional[datetime] = None


class TenantUsageResponse(BaseModel):
    current_users: int = 0
    max_users: int = 10
    current_documents: int = 0
    max_documents: int = 1000
    queries_today: int = 0
    max_queries_per_day: int = 500
    plan: str = 'free'
