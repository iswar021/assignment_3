from __future__ import annotations

from dataclasses import dataclass

from fastapi import Header, HTTPException, status

from sk_assistant.config import Settings


@dataclass
class AuthContext:
    api_key_id: str
    team: str


class KeyResolver:
    def __init__(self, settings: Settings) -> None:
        self._keys = settings.parse_api_keys()
        self._revoked = settings.parse_revoked_keys()

    def resolve(self, api_key: str | None) -> AuthContext:
        if not api_key:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
        if api_key in self._revoked or api_key not in self._keys:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
        team = self._keys[api_key]
        return AuthContext(api_key_id=_hash_key(api_key), team=team)


def _hash_key(key: str) -> str:
    import hashlib

    return hashlib.sha256(key.encode()).hexdigest()[:12]


def require_api_key(
    settings: Settings,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> AuthContext:
    resolver = KeyResolver(settings)
    return resolver.resolve(x_api_key)