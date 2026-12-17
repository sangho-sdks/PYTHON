"""Flux durable et ordonné des événements de la plateforme (Connect) — clé secrète, Partenaire Plateforme.

Les webhooks ne sont qu'une notification best-effort : après une panne, relisez ce flux depuis votre
dernier curseur pour rattraper exactement ce qui a été manqué, sans rien perdre ni dupliquer.
"""

from __future__ import annotations

from sangho._base import BaseResource


class Events(BaseResource):
    """``client.events`` — ``GET /v1/events/``."""

    _path = "/events/"

    def list(self, since: str | None = None, limit: int | None = None) -> dict:
        """``since`` : curseur opaque reçu dans ``next_cursor`` d'un appel précédent (absent au premier
        appel). ``limit`` : nombre maximum d'événements à renvoyer (défaut raisonnable, plafonné côté
        serveur). La réponse porte ``data`` (liste d'enveloppes, même format que les webhooks),
        ``next_cursor`` (à renvoyer tel quel à l'appel suivant) et ``has_more``.
        """
        self._client.assert_secret_key("events.list")
        params = {"since": since, "limit": limit}
        return self._client.get(
            self._path, params={k: v for k, v in params.items() if v is not None}
        )
