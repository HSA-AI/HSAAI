"""Strict Keycloak + OPA boundary for the opt-in unified intelligence pilot.
No fallback verifier, policy bypass, forwarded identity headers or prompt data.
"""
import logging
import os
import time

import httpx
import jwt
from fastapi import Header, HTTPException
from starlette.concurrency import run_in_threadpool
from common.security.request_policy import (
    verified_scope, tenant_context, workspace_context, authorization_context,
)
from backend_core.security import rbac
from backend_core.config import settings
from unified_runtime.tools import TOOLS

logger = logging.getLogger(__name__)
ACTIONS = {
    'plan': ('agents:admin',),
    'knowledge.search': ('knowledge:read',),
    'knowledge.graph.search': ('knowledge:read', 'graph:read'),
    'tools.catalog': ('agents:execute',),
    'tools.preview': ('agents:execute',),
    'orchestration.suggest': ('agents:execute', 'workflows:execute'),
    'orchestration.prepare': ('agents:execute', 'workflows:execute'),
    'orchestration.execute': ('agents:execute', 'workflows:execute'),
    'orchestration.status': ('agents:execute', 'workflows:execute'),
}
TOOL_ACTIONS = {'tools.preview', 'orchestration.prepare', 'orchestration.execute'}


class PolicyDenied(RuntimeError): pass
class PolicyUnavailable(RuntimeError): pass


def _scope(claims):
    try:
        tenant, workspace = verified_scope(claims)
    except ValueError:
        raise PolicyDenied('Explicit scope required') from None
    actor = claims.get('sub')
    if (not isinstance(actor, str) or not actor.strip() or len(actor) > 128 or
            any(v != v.strip() or v == 'default' or len(v) > 64 for v in (tenant, workspace))):
        raise PolicyDenied('Explicit identity and scope required')
    return actor, tenant, workspace


async def authenticate(authorization):
    """Fetch current JWKS directly; no auth-service fallback or audience opt-out."""
    if not isinstance(authorization, str) or not authorization.lower().startswith('bearer '):
        raise HTTPException(401, 'Bearer token required')
    token = authorization.split(' ', 1)[1].strip()
    if not token or len(token) > 16384:
        raise HTTPException(401, 'Invalid bearer token')
    try:
        header = jwt.get_unverified_header(token)
        if header.get('alg') != 'RS256' or not isinstance(header.get('kid'), str) or not header['kid']:
            raise jwt.InvalidTokenError('Invalid JWT header')
    except jwt.InvalidTokenError:
        raise HTTPException(401, 'Invalid bearer token') from None
    try:
        async with httpx.AsyncClient(timeout=4, trust_env=False, follow_redirects=False) as client:
            response = await client.get(rbac.KEYCLOAK_JWKS_URL)
            response.raise_for_status()
            keys = response.json()['keys']
        if not isinstance(keys, list) or any(not isinstance(k, dict) for k in keys):
            raise ValueError('Invalid JWKS')
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise HTTPException(503, 'Identity provider unavailable') from None
    matches = [k for k in keys if k.get('kid') == header['kid'] and k.get('kty') == 'RSA'
               and k.get('use', 'sig') == 'sig' and k.get('alg', 'RS256') == 'RS256']
    if len(matches) != 1:
        raise HTTPException(401, 'Invalid bearer token')
    try:
        claims = jwt.decode(token, jwt.PyJWK.from_dict(matches[0]).key, algorithms=['RS256'],
                            issuer=rbac.KEYCLOAK_ISSUER, audience=rbac.KEYCLOAK_AUDIENCE,
                            options={'require': ['exp', 'iat', 'iss', 'aud', 'sub', 'azp', 'typ']})
        clients = {v.strip() for v in os.getenv('HSAAI_PILOT_ALLOWED_CLIENTS', settings.keycloak_client_id).split(',') if v.strip()}
        if claims.get('typ') != 'Bearer' or not isinstance(claims.get('azp'), str) or claims['azp'] not in clients:
            raise jwt.InvalidTokenError('Invalid access token or client')
    except (jwt.PyJWTError, ValueError, TypeError, KeyError):
        raise HTTPException(401, 'Invalid bearer token') from None
    # Accept realm and configured API-client roles only, not generic role aliases.
    claims.pop('role', None)
    claims.pop('roles', None)
    claims['roles'] = rbac._roles_from_claims(claims)
    try:
        _, tenant, workspace = _scope(claims)
    except PolicyDenied:
        raise HTTPException(403, 'Verified identity and scope required') from None
    tenant_context.set(tenant)
    workspace_context.set(workspace)
    authorization_context.set(authorization)
    return claims


def authorize(claims, action, *, tool_id=None):
    """Only exact boolean true grants access. Never send raw JWTs or inputs to OPA."""
    actor, tenant, workspace = _scope(claims)
    roles = claims.get('roles')
    if (action not in ACTIONS or not isinstance(roles, list) or
            any(not isinstance(r, str) for r in roles) or 'hsaai_admin' not in roles or
            not all(rbac.has_permission(claims, p) for p in ('chat:write', *ACTIONS[action]))):
        raise PolicyDenied('Pilot access denied')
    exp = claims.get('exp')
    if type(exp) not in (int, float) or not exp > time.time():
        raise PolicyDenied('Token expired')
    if tool_id is not None and (action not in TOOL_ACTIONS or tool_id not in TOOLS):
        raise PolicyDenied('Tool access denied')
    data = {'subject': {'sub': actor, 'tenant_id': tenant, 'workspace_id': workspace, 'roles': roles},
            'resource': {'tenant_id': tenant, 'workspace_id': workspace},
            'action': action, 'mode': 'read_only_pilot'}
    if tool_id is not None:
        data['tool'] = {'id': tool_id, 'agent': TOOLS[tool_id].agent}
    try:
        url = os.getenv('HSAAI_PILOT_OPA_URL', 'http://opa-pilot:8181').rstrip('/')
        with httpx.Client(timeout=3, trust_env=False, follow_redirects=False) as client:
            response = client.post(url + '/v1/data/hsaai/unified_pilot/allow', json={'input': data})
            response.raise_for_status()
            decision = response.json()['result']
        if type(decision) is not bool:
            raise ValueError('Invalid decision')
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        logger.warning('unified_pilot_policy_unavailable action=%s', action)
        raise PolicyUnavailable('Policy service unavailable') from None
    if not decision:
        logger.warning('unified_pilot_policy_denied action=%s', action)
        raise PolicyDenied('Policy denied')


def check_http(claims, action):
    try:
        authorize(claims, action)
    except PolicyDenied:
        raise HTTPException(403, 'Pilot policy denied') from None
    except PolicyUnavailable:
        raise HTTPException(503, 'Pilot policy unavailable') from None


def require_pilot(action):
    if action not in ACTIONS:
        raise ValueError('Unknown pilot action')
    async def dependency(authorization: str | None = Header(default=None)):
        claims = await authenticate(authorization)
        if os.getenv('HSAAI_UNIFIED_PILOT', '0') != '1':
            raise HTTPException(503, 'Unified pilot disabled')
        await run_in_threadpool(check_http, claims, action)
        return claims
    return dependency
