import json
import time
from dataclasses import dataclass
from typing import Optional, Tuple

import jwt
import requests
from django.conf import settings
from django.contrib.auth.models import Group, User
from rest_framework import authentication, exceptions


@dataclass
class _JWKSCache:
    jwks: Optional[dict] = None
    fetched_at: float = 0.0


_JWKS_CACHE = _JWKSCache()


def _get_jwks() -> dict:
    now = time.time()
    if _JWKS_CACHE.jwks and (now - _JWKS_CACHE.fetched_at) < 300:
        return _JWKS_CACHE.jwks

    url = f"{settings.KEYCLOAK_SERVER_URL}/realms/{settings.KEYCLOAK_REALM}/protocol/openid-connect/certs"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    jwks = r.json()

    _JWKS_CACHE.jwks = jwks
    _JWKS_CACHE.fetched_at = now
    return jwks


def _get_public_key_for_token(token: str):
    jwks = _get_jwks()
    unverified_header = jwt.get_unverified_header(token)
    kid = unverified_header.get("kid")
    for key in jwks.get("keys", []):
        if key.get("kid") == kid:
            return jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key))
    raise exceptions.AuthenticationFailed("Public key not found for token")


def _sync_groups_from_roles(user: User, roles: list[str]):
    wanted = {"admin", "moderator", "analyst", "user"}
    roles = [r for r in roles if r in wanted]
    for name in wanted:
        Group.objects.get_or_create(name=name)
    user.groups.clear()
    for r in roles:
        user.groups.add(Group.objects.get(name=r))


class KeycloakJWTAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request) -> Optional[Tuple[User, None]]:
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return None

        token = auth.split(" ", 1).strip()[3]
        if not token:
            raise exceptions.AuthenticationFailed("Empty Bearer token")

        public_key = _get_public_key_for_token(token)

        try:
            payload = jwt.decode(
                token,
                public_key,
                algorithms=["RS256"],
                audience=settings.KEYCLOAK_AUDIENCE,
                options={"verify_signature": True, "verify_aud": True, "verify_exp": True},
            )
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed("Token expired")
        except jwt.PyJWTError as e:
            raise exceptions.AuthenticationFailed(f"Token invalid: {e}")

        username = payload.get("preferred_username") or payload.get("email")
        email = payload.get("email") or ""
        first_name = payload.get("given_name") or ""
        last_name = payload.get("family_name") or ""

        if not username:
            raise exceptions.AuthenticationFailed("Token has no username/email")

        user, _ = User.objects.get_or_create(username=username, defaults={"email": email})
        if email and user.email != email:
            user.email = email
        if first_name and user.first_name != first_name:
            user.first_name = first_name
        if last_name and user.last_name != last_name:
            user.last_name = last_name
        user.is_active = True
        user.save()

        roles = (payload.get("realm_access") or {}).get("roles") or []
        _sync_groups_from_roles(user, roles)

        return (user, None)
