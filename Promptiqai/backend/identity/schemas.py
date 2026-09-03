"""
Pydantic schemas for Identity Management operations.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class UserCreate(BaseModel):
    email: str = Field(..., min_length=5)
    name: str = ''
    role: str = Field(default='analyst', pattern=r'^(analyst|manager|admin)$')
    department: str = ''
    password: Optional[str] = None
    tenant_id: Optional[int] = None


class UserUpdate(BaseModel):
    display_name: Optional[str] = None
    department: Optional[str] = None
    role: Optional[str] = None
    email: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    email: str
    role: str = 'analyst'
    department: str = ''
    display_name: str = ''
    status: str = 'active'
    created_at: Optional[datetime] = None
    tenant_id: Optional[int] = None


class UserActivityResponse(BaseModel):
    total_queries: int = 0
    queries_this_week: int = 0
    last_active: Optional[str] = None
    recent_queries: list = []


class BulkImportResponse(BaseModel):
    imported: int = 0
    skipped: int = 0
    errors: list = []
    total_processed: int = 0


class GroupCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    permissions: dict = {}
    tenant_id: Optional[int] = None


class GroupUpdate(BaseModel):
    name: Optional[str] = None
    permissions: Optional[dict] = None


class GroupResponse(BaseModel):
    id: int
    name: str
    permissions: dict = {}
    member_count: int = 0
    created_at: Optional[datetime] = None


class GroupMemberAdd(BaseModel):
    user_id: int


class PaginatedUsersResponse(BaseModel):
    users: list = []
    total: int = 0
    page: int = 1
    per_page: int = 20
    total_pages: int = 0
