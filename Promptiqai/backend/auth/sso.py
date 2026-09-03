"""
Enterprise SSO Provider — OIDC (OpenID Connect) Flow.
Supports Azure AD, Okta, Google Workspace, and Keycloak.
Handles login initiation, callback processing, and user matching/creation.
"""

import os, json, secrets, hashlib
from datetime import datetime, timedelta
from urllib.parse import urlencode, quote
import requests

from .models import get_sso_config_with_secret

# In-memory state store (in production, use Redis)
_state_store = {}

# Known provider metadata endpoints
PROVIDER_METADATA = {
    'azure_ad': 'https://login.microsoftonline.com/{tenant_id}/v2.0/.well-known/openid-configuration',
    'okta': 'https://{domain}/.well-known/openid-configuration',
    'google': 'https://accounts.google.com/.well-known/openid-configuration',
    'keycloak': '{base_url}/realms/{realm}/.well-known/openid-configuration',
}


class SSOProvider:
    """
    Handles OIDC authentication flow for enterprise SSO.
    
    Flow:
    1. User clicks "Login with SSO" → initiate_login() generates auth URL
    2. User authenticates at IdP → IdP redirects back with code
    3. handle_callback() exchanges code for token, extracts user info
    4. User is created/matched in local DB, app JWT is issued
    """

    def __init__(self, tenant_id: int):
        self.tenant_id = tenant_id
        self.config = get_sso_config_with_secret(tenant_id)
        if not self.config:
            raise ValueError(f'No SSO configuration found for tenant {tenant_id}')
        self.provider = self.config['provider']
        self.client_id = self.config['client_id']
        self.client_secret = self.config['client_secret']
        self.scopes = self.config.get('scopes', 'openid email profile')
        self.attribute_mapping = self.config.get('attribute_mapping', {})
        self._resolve_endpoints()

    def _resolve_endpoints(self):
        """Resolve authorization, token, and userinfo endpoints."""
        # Try metadata URL first
        if self.config.get('metadata_url'):
            try:
                meta = requests.get(self.config['metadata_url'], timeout=10).json()
                self.authorization_url = meta.get('authorization_endpoint', '')
                self.token_url = meta.get('token_endpoint', '')
                self.userinfo_url = meta.get('userinfo_endpoint', '')
                return
            except Exception:
                pass

        # Fall back to explicit URLs from config
        self.authorization_url = self.config.get('authorization_url', '')
        self.token_url = self.config.get('token_url', '')
        self.userinfo_url = self.config.get('userinfo_url', '')

    def initiate_login(self, redirect_uri: str) -> dict:
        """
        Generate OIDC authorization URL for the user to authenticate.
        Returns: {auth_url, state} — redirect user to auth_url.
        """
        if not self.authorization_url:
            raise ValueError('Authorization URL not configured. Check SSO settings.')

        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(16)

        # Store state for validation on callback
        _state_store[state] = {
            'tenant_id': self.tenant_id,
            'nonce': nonce,
            'created_at': datetime.utcnow().isoformat(),
            'redirect_uri': redirect_uri,
        }

        params = {
            'client_id': self.client_id,
            'response_type': 'code',
            'scope': self.scopes,
            'redirect_uri': redirect_uri,
            'state': state,
            'nonce': nonce,
        }

        # Azure AD specific
        if self.provider == 'azure_ad':
            params['response_mode'] = 'query'

        auth_url = f"{self.authorization_url}?{urlencode(params)}"
        return {'auth_url': auth_url, 'state': state}

    def handle_callback(self, code: str, state: str) -> dict:
        """
        Handle IdP callback — exchange code for token, extract user info.
        Returns: {email, name, provider_id, attributes}
        """
        # Validate state
        state_data = _state_store.pop(state, None)
        if not state_data:
            raise ValueError('Invalid or expired SSO state. Please try logging in again.')

        if not self.token_url:
            raise ValueError('Token URL not configured. Check SSO settings.')

        redirect_uri = state_data.get('redirect_uri', '')

        # Exchange code for token
        token_data = self._exchange_code(code, redirect_uri)
        access_token = token_data.get('access_token')
        id_token = token_data.get('id_token')

        if not access_token:
            raise ValueError('Failed to obtain access token from identity provider.')

        # Get user info
        user_info = self._get_user_info(access_token, id_token)
        return user_info

    def _exchange_code(self, code: str, redirect_uri: str) -> dict:
        """Exchange authorization code for access token."""
        payload = {
            'grant_type': 'authorization_code',
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'code': code,
            'redirect_uri': redirect_uri,
        }

        try:
            resp = requests.post(self.token_url, data=payload, timeout=15)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            raise ValueError(f'Token exchange failed: {str(e)}')

    def _get_user_info(self, access_token: str, id_token: str = None) -> dict:
        """Fetch user information from IdP userinfo endpoint or decode ID token."""
        user_info = {}

        # Try userinfo endpoint
        if self.userinfo_url:
            try:
                resp = requests.get(
                    self.userinfo_url,
                    headers={'Authorization': f'Bearer {access_token}'},
                    timeout=10
                )
                resp.raise_for_status()
                user_info = resp.json()
            except Exception:
                pass

        # Decode ID token as fallback (basic JWT decode without verification for user info)
        if not user_info and id_token:
            try:
                import base64
                parts = id_token.split('.')
                if len(parts) >= 2:
                    payload = parts[1] + '=' * (4 - len(parts[1]) % 4)
                    user_info = json.loads(base64.urlsafe_b64decode(payload))
            except Exception:
                pass

        if not user_info:
            raise ValueError('Could not retrieve user information from identity provider.')

        # Map attributes using configured mapping
        email_key = self.attribute_mapping.get('email', 'email')
        name_key = self.attribute_mapping.get('name', 'name')
        role_key = self.attribute_mapping.get('role', 'role')

        return {
            'email': user_info.get(email_key, user_info.get('email', '')),
            'name': user_info.get(name_key, user_info.get('name', '')),
            'provider_role': user_info.get(role_key, ''),
            'provider_id': user_info.get('sub', user_info.get('oid', '')),
            'provider': self.provider,
            'raw_attributes': user_info,
        }

    @staticmethod
    def validate_state(state: str) -> dict:
        """Validate and consume a state token. Returns state data or None."""
        return _state_store.get(state)

    @staticmethod
    def cleanup_expired_states(max_age_minutes: int = 10):
        """Remove expired state tokens."""
        cutoff = datetime.utcnow() - timedelta(minutes=max_age_minutes)
        expired = [
            k for k, v in _state_store.items()
            if datetime.fromisoformat(v['created_at']) < cutoff
        ]
        for k in expired:
            _state_store.pop(k, None)
