from __future__ import annotations

from sangho._base_async import AsyncBaseResource


class InvoiceSettings(AsyncBaseResource):
    """``client.invoices.settings`` — mêmes méthodes que la version synchrone (voir `sangho.resources.invoices`)."""

    _path = "/invoices/settings/"

    async def retrieve(self) -> dict:
        self._client.assert_secret_key("invoices.settings.retrieve")
        return await self._client.get(self._path)

    async def update(self, **payloads) -> dict:
        self._client.assert_secret_key("invoices.settings.update")
        return await self._client.patch(self._path, body=payloads)


class Invoices(AsyncBaseResource):
    _path = "/invoices/"

    def __init__(self, client) -> None:
        super().__init__(client)
        self.settings = InvoiceSettings(client)

    async def list(self, **criteria) -> dict:
        self._client.assert_secret_key("invoices.list")
        return await self._client.get(self._path, params=criteria or None)

    async def retrieve(self, id: str) -> dict:
        self._client.assert_secret_key("invoices.retrieve")
        return await self._client.get(f"{self._path}{id}/")

    async def create(
        self, customer: str | None = None, *, idempotency_key: str | None = None, **opts
    ) -> dict:
        self._client.assert_secret_key("invoices.create")
        body = dict(opts)
        if customer is not None:
            body["customer"] = customer
        return await self._client.post(self._path, body=body, idempotency_key=idempotency_key)

    async def update(self, id: str, **payloads) -> dict:
        self._client.assert_secret_key("invoices.update")
        return await self._client.patch(f"{self._path}{id}/", body=payloads)

    async def delete(self, id: str) -> None:
        self._client.assert_secret_key("invoices.delete")
        return await self._client.delete(f"{self._path}{id}/")

    async def send_invoice(self, id: str, to: str | None = None) -> dict:
        self._client.assert_secret_key("invoices.send_invoice")
        return await self._client.post(f"{self._path}{id}/send/", body={"to": to} if to else {})

    async def remind(self, id: str, to: str | None = None) -> dict:
        self._client.assert_secret_key("invoices.remind")
        return await self._client.post(f"{self._path}{id}/remind/", body={"to": to} if to else {})

    async def pay(self, id: str, **payloads) -> dict:
        """Enregistre un règlement hors ligne (total ou partiel). Sans ``amount`` : solde restant."""
        self._client.assert_secret_key("invoices.pay")
        return await self._client.post(f"{self._path}{id}/pay/", body=payloads)

    async def void(self, id: str) -> dict:
        self._client.assert_secret_key("invoices.void")
        return await self._client.post(f"{self._path}{id}/void/")

    async def mark_uncollectible(self, id: str) -> dict:
        self._client.assert_secret_key("invoices.mark_uncollectible")
        return await self._client.post(f"{self._path}{id}/mark-uncollectible/")

    async def duplicate(self, id: str) -> dict:
        self._client.assert_secret_key("invoices.duplicate")
        return await self._client.post(f"{self._path}{id}/duplicate/")

    async def rotate_link(self, id: str) -> dict:
        self._client.assert_secret_key("invoices.rotate_link")
        return await self._client.post(f"{self._path}{id}/rotate-link/")

    async def get_pdf_url(self, id: str) -> dict:
        """Return a signed, expiring URL to the invoice PDF: {"url", "expires_at"}."""
        self._client.assert_secret_key("invoices.get_pdf_url")
        return await self._client.get(f"{self._path}{id}/pdf/")

    async def options(self) -> dict:
        return await self._client.options(self._path)
