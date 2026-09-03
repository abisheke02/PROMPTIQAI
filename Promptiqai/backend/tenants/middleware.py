"""
Tenant Resolution Middleware.
Extracts tenant context from request headers or JWT payload
and makes it available to downstream route handlers via request.state.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from .models import get_tenant_by_slug, get_tenant


class TenantMiddleware(BaseHTTPMiddleware):
    """
    Middleware that resolves tenant context for each request.

    Resolution order:
    1. X-Tenant-Slug header (explicit tenant selection)
    2. JWT payload 'tenant_id' field (embedded in token)
    3. None (single-tenant mode — backward compatible)

    Sets request.state.tenant_id and request.state.tenant_slug.
    """

    # Paths that should skip tenant resolution
    SKIP_PATHS = {'/health', '/auth/login', '/docs', '/openapi.json', '/redoc'}

    async def dispatch(self, request: Request, call_next):
        # Skip tenant resolution for public endpoints
        path = request.url.path
        if any(path.startswith(p) for p in self.SKIP_PATHS):
            request.state.tenant_id = None
            request.state.tenant_slug = None
            return await call_next(request)

        tenant_id = None
        tenant_slug = None

        # Method 1: X-Tenant-Slug header
        slug_header = request.headers.get('X-Tenant-Slug')
        if slug_header:
            tenant = get_tenant_by_slug(slug_header)
            if tenant:
                if not tenant['is_active']:
                    return JSONResponse(
                        status_code=403,
                        content={'detail': 'Tenant is deactivated'}
                    )
                tenant_id = tenant['id']
                tenant_slug = tenant['slug']
            else:
                # Don't block — just set to None (backward compat)
                pass

        # Method 2: Check if JWT has tenant_id (parsed later in auth)
        # This is handled by individual routes that need tenant context
        # We just set what we found from headers here

        request.state.tenant_id = tenant_id
        request.state.tenant_slug = tenant_slug

        response = await call_next(request)
        return response


def get_request_tenant_id(request: Request) -> int:
    """
    Helper to extract tenant_id from request state.
    Returns None if no tenant context (single-tenant mode).
    """
    return getattr(request.state, 'tenant_id', None)
