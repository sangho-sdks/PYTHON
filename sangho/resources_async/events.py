"""Flux durable et ordonné des événements de la plateforme (Connect), version asynchrone.

Voir ``sangho.resources.events`` (version synchrone) pour le détail.
"""

from __future__ import annotations

from sangho._base_async import AsyncBaseResource


class Events(AsyncBaseResource):
    """``client.events`` — mêmes méthodes que la version synchrone."""

    _path = "/events/"

    async def list(self, since: str | None = None, limit: int | None = None) -> dict:
        self._client.assert_secret_key("events.list")
        params = {"since": since, "limit": limit}
        return await self._client.get(
            self._path, params={k: v for k, v in params.items() if v is not None}
        )
