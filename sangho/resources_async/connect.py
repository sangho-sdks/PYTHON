"""Marketplace / Connect (version asynchrone) : comptes des vendeurs et KYC hébergé par Sangho.

Réservé aux Apps ayant le statut **Partenaire Plateforme** — voir ``sangho.resources.connect``
(version synchrone) pour le détail ; une App marchande ordinaire (B2C) reçoit un 403
``sangho.SanghoPlatformPartnerRequiredError``.
"""

from __future__ import annotations

from sangho._base_async import AsyncBaseResource
from sangho._errors import SanghoValidationError
from sangho.resources.connect import _require_key


class ConnectAccounts(AsyncBaseResource):
    """``client.connect.accounts`` — mêmes méthodes que la version synchrone (voir `sangho.resources.connect`)."""

    _path = "/connect/accounts/"

    async def create(
        self,
        external_id: str,
        email: str = "",
        business_name: str = "",
        phone: str = "",
        *,
        managed: bool = False,
        idempotency_key: str | None = None,
    ) -> dict:
        self._client.assert_secret_key("connect.accounts.create")
        body = {
            "external_id": str(external_id),
            "email": email,
            "business_name": business_name,
            "phone": phone,
            "managed": managed,
        }
        return await self._client.post(self._path, body=body, idempotency_key=idempotency_key)

    async def retrieve(self, id: str) -> dict:
        self._client.assert_secret_key("connect.accounts.retrieve")
        return await self._client.get(f"{self._path}{id}/")

    async def list(self) -> dict:
        self._client.assert_secret_key("connect.accounts.list")
        return await self._client.get(self._path)

    async def reissue_claim_token(self, id: str) -> dict:
        self._client.assert_secret_key("connect.accounts.reissue_claim_token")
        return await self._client.post(f"{self._path}{id}/claim-token/")

    async def create_kyc_session(
        self,
        id: str,
        return_url: str,
        refresh_url: str = "",
        *,
        idempotency_key: str | None = None,
    ) -> dict:
        self._client.assert_secret_key("connect.accounts.create_kyc_session")
        body = {"return_url": return_url}
        if refresh_url:
            body["refresh_url"] = refresh_url
        return await self._client.post(
            f"{self._path}{id}/kyc-session/", body=body, idempotency_key=idempotency_key
        )

    async def balance(self, id: str) -> dict:
        self._client.assert_secret_key("connect.accounts.balance")
        return await self._client.get(f"{self._path}{id}/balance/")

    async def create_payout(
        self, id: str, amount, destination: str, *, idempotency_key: str
    ) -> dict:
        self._client.assert_secret_key("connect.accounts.create_payout")
        key = _require_key("connect.accounts.create_payout", idempotency_key)
        return await self._client.post(
            f"{self._path}{id}/payouts/",
            body={"amount": amount, "destination": destination},
            idempotency_key=key,
        )

    async def list_payouts(self, id: str) -> dict:
        self._client.assert_secret_key("connect.accounts.list_payouts")
        return await self._client.get(f"{self._path}{id}/payouts/")

    async def kyc_attestation(self, id: str, level: int, reference: str, attested_at: str) -> dict:
        self._client.assert_secret_key("connect.accounts.kyc_attestation")
        body = {"level": level, "reference": reference, "attested_at": attested_at}
        return await self._client.post(f"{self._path}{id}/kyc-attestation/", body=body)

    async def suspend(self, id: str, reason: str = "") -> dict:
        self._client.assert_secret_key("connect.accounts.suspend")
        return await self._client.post(
            f"{self._path}{id}/suspend/", body={"reason": reason} if reason else {}
        )

    async def resume(self, id: str) -> dict:
        self._client.assert_secret_key("connect.accounts.resume")
        return await self._client.post(f"{self._path}{id}/resume/")

    async def stats(self, id: str, since: str | None = None, until: str | None = None) -> dict:
        self._client.assert_secret_key("connect.accounts.stats")
        params = {"from": since, "to": until}
        return await self._client.get(
            f"{self._path}{id}/stats/", params={k: v for k, v in params.items() if v}
        )

    async def list_destinations(self, id: str) -> dict:
        self._client.assert_secret_key("connect.accounts.list_destinations")
        return await self._client.get(f"{self._path}{id}/destinations/")

    async def create_destination(
        self,
        id: str,
        kind: str,
        *,
        phone_number: str = "",
        card_token: str = "",
        card_holder: str = "",
        card_last4: str = "",
        is_default: bool = False,
    ) -> dict:
        self._client.assert_secret_key("connect.accounts.create_destination")
        body = {
            "kind": kind,
            "phone_number": phone_number,
            "card_token": card_token,
            "card_holder": card_holder,
            "card_last4": card_last4,
            "is_default": is_default,
        }
        return await self._client.post(f"{self._path}{id}/destinations/", body=body)

    async def delete_destination(self, id: str, destination_id: str) -> None:
        self._client.assert_secret_key("connect.accounts.delete_destination")
        return await self._client.delete(f"{self._path}{id}/destinations/{destination_id}/")


class ConnectPayoutKinds(AsyncBaseResource):
    """``client.connect.payout_kinds`` — mêmes méthodes que la version synchrone."""

    async def list(self) -> dict:
        self._client.assert_secret_key("connect.payout_kinds.list")
        return await self._client.get("/connect/payout-kinds/")


class ConnectStats(AsyncBaseResource):
    """``client.connect.stats`` — mêmes méthodes que la version synchrone."""

    async def retrieve(self, since: str | None = None, until: str | None = None) -> dict:
        self._client.assert_secret_key("connect.stats.retrieve")
        params = {"from": since, "to": until}
        return await self._client.get(
            "/connect/stats/", params={k: v for k, v in params.items() if v}
        )


class ConnectPayments(AsyncBaseResource):
    """``client.connect.payments`` — mêmes méthodes que la version synchrone (voir `sangho.resources.connect`)."""

    _path = "/connect/payments/"

    async def retrieve(self, id: str) -> dict:
        self._client.assert_secret_key("connect.payments.retrieve")
        return await self._client.get(f"{self._path}{id}/")

    async def release(
        self,
        id: str,
        *,
        delivery_account: str | None = None,
        delivery_commission=None,
        commission=None,
        idempotency_key: str,
    ) -> dict:
        self._client.assert_secret_key("connect.payments.release")
        key = _require_key("connect.payments.release", idempotency_key)
        body: dict = {}
        if delivery_account:
            body["delivery_account"] = delivery_account
            body["delivery_commission"] = (
                delivery_commission if delivery_commission is not None else 0
            )
        if commission is not None:
            body["commission"] = commission
        return await self._client.post(f"{self._path}{id}/release/", body=body, idempotency_key=key)

    async def refund(
        self, id: str, scope: str, amount=None, reason: str = "", *, idempotency_key: str
    ) -> dict:
        self._client.assert_secret_key("connect.payments.refund")
        key = _require_key("connect.payments.refund", idempotency_key)
        if scope not in ("product", "full", "amount"):
            raise SanghoValidationError(
                raw={"message": 'scope doit valoir "product", "full" ou "amount".'}
            )
        body: dict = {"scope": scope}
        if amount is not None:
            body["amount"] = amount
        if reason:
            body["reason"] = reason
        return await self._client.post(f"{self._path}{id}/refund/", body=body, idempotency_key=key)

    async def freeze(self, id: str, *, idempotency_key: str | None = None) -> dict:
        self._client.assert_secret_key("connect.payments.freeze")
        return await self._client.post(
            f"{self._path}{id}/freeze/", body={}, idempotency_key=idempotency_key
        )

    async def unfreeze(self, id: str, *, idempotency_key: str | None = None) -> dict:
        self._client.assert_secret_key("connect.payments.unfreeze")
        return await self._client.post(
            f"{self._path}{id}/unfreeze/", body={}, idempotency_key=idempotency_key
        )

    async def simulate_payment(self, id: str) -> dict:
        self._client.assert_secret_key("connect.payments.simulate_payment")
        return await self._client.post(f"{self._path}{id}/simulate-payment/", body={})


class Connect(AsyncBaseResource):
    def __init__(self, client) -> None:
        super().__init__(client)
        self.accounts = ConnectAccounts(client)
        self.payments = ConnectPayments(client)
        self.payout_kinds = ConnectPayoutKinds(client)
        self.stats = ConnectStats(client)
