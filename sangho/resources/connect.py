"""Marketplace / Connect : comptes des vendeurs d'une plateforme et KYC hébergé par Sangho.

Réservé aux Apps ayant le statut **Partenaire Plateforme** (approuvé manuellement par Sangho
depuis le back-office, après une demande faite sur le dashboard). Une clé secrète valide ne
suffit pas : une App marchande ordinaire (B2C) reçoit un 403
``sangho.SanghoPlatformPartnerRequiredError`` sur n'importe quel appel ci-dessous.
"""

from __future__ import annotations

from sangho._base import BaseResource
from sangho._errors import SanghoValidationError


def _require_key(method: str, idempotency_key: str | None) -> str:
    """Les écritures d'argent exigent une clé d'idempotence STABLE (ex. ``release-<commande>``) : un rejeu ne doit jamais dupliquer l'opération."""
    if not idempotency_key or not isinstance(idempotency_key, str):
        raise SanghoValidationError(
            raw={
                "message": f"'{method}' exige une clé d'idempotence stable (idempotency_key=…), ex : 'release-<order_id>'."
            }
        )
    return idempotency_key


class ConnectAccounts(BaseResource):
    """``client.connect.accounts`` — clé secrète uniquement.

    Un compte a la forme ``{"id": "acct_…", "object": "account", "external_id", "email", "business_name",
    "status", "charges_enabled", "payouts_enabled", "kyc_level", "livemode", "created", "management_mode",
    "kyc_attested_level", "suspended"}`` avec ``status`` ∈ ``pending_claim`` → ``linked`` (réclamé) →
    ``active`` (KYC validé) ; ``restricted`` et ``disabled`` coupent les encaissements. Les capacités sont
    posées par Sangho, jamais par la plateforme.

    Deux modes de KYC : **réclamation** (``managed=False``, défaut) — Sangho fait le KYC du vendeur via
    ``create_kyc_session`` ; **compte géré** (``managed=True``) — la plateforme fait elle-même le KYC et
    l'atteste via ``kyc_attestation`` (le mode doit être accordé par Sangho, sinon ``422 managed_not_enabled``).
    Voir le guide « Connect — comptes gérés ».
    """

    _path = "/connect/accounts/"

    def create(
        self,
        external_id: str,
        email: str = "",
        business_name: str = "",
        phone: str = "",
        *,
        managed: bool = False,
        idempotency_key: str | None = None,
    ) -> dict:
        """Crée (ou retrouve) le compte d'un vendeur — IDEMPOTENT par ``external_id`` ; la réponse a la même
        forme que le compte existe déjà ou non (anti-énumération).

        ``email`` est obligatoire en mode réclamation (``managed=False``, sinon ``422 email_required``) et
        facultatif en mode compte géré (``managed=True`` : le vendeur n'est jamais contacté par Sangho).

        ``claim_token`` n'est renvoyé QU'À la création d'un compte en mode réclamation : transmettez-le au
        vendeur par e-mail, sans le stocker ni le journaliser (``reissue_claim_token`` en émet un nouveau).
        """
        self._client.assert_secret_key("connect.accounts.create")
        body = {
            "external_id": str(external_id),
            "email": email,
            "business_name": business_name,
            "phone": phone,
            "managed": managed,
        }
        return self._client.post(self._path, body=body, idempotency_key=idempotency_key)

    def retrieve(self, id: str) -> dict:
        """Lit un compte : statut, capacités et niveau KYC (resynchronisation, mode dégradé)."""
        self._client.assert_secret_key("connect.accounts.retrieve")
        return self._client.get(f"{self._path}{id}/")

    def list(self) -> dict:
        """Liste les comptes de la plateforme (``{"object": "list", "data": [...]}``, non paginée)."""
        self._client.assert_secret_key("connect.accounts.list")
        return self._client.get(self._path)

    def reissue_claim_token(self, id: str) -> dict:
        """Réémet le jeton de réclamation d'un compte encore ``pending_claim`` ; l'ancien est invalidé."""
        self._client.assert_secret_key("connect.accounts.reissue_claim_token")
        return self._client.post(f"{self._path}{id}/claim-token/")

    def create_kyc_session(
        self,
        id: str,
        return_url: str,
        refresh_url: str = "",
        *,
        idempotency_key: str | None = None,
    ) -> dict:
        """Lance le KYC hébergé par Sangho ; redirigez le vendeur vers ``session["url"]`` (valable ~1 h).

        Le compte doit avoir été réclamé (sinon `SanghoConflictError`, code ``account_not_claimed``) ;
        les adresses doivent être en https. Le résultat revient par les événements ``kyc.updated`` /
        ``account.updated``.
        """
        self._client.assert_secret_key("connect.accounts.create_kyc_session")
        body = {"return_url": return_url}
        if refresh_url:
            body["refresh_url"] = refresh_url
        return self._client.post(
            f"{self._path}{id}/kyc-session/", body=body, idempotency_key=idempotency_key
        )

    def balance(self, id: str) -> dict:
        """Soldes du compte : ``available``, ``held``, ``frozen``, ``reserve``, ``negative``, ``paid_out`` (chaînes décimales) — source de vérité pour l'affichage."""
        self._client.assert_secret_key("connect.accounts.balance")
        return self._client.get(f"{self._path}{id}/balance/")

    def create_payout(self, id: str, amount, destination: str, *, idempotency_key: str) -> dict:
        """Retrait vers Mobile Money / banque : limité au disponible POSITIF (refus ``negative_balance`` / ``insufficient_available`` / KYC)."""
        self._client.assert_secret_key("connect.accounts.create_payout")
        key = _require_key("connect.accounts.create_payout", idempotency_key)
        return self._client.post(
            f"{self._path}{id}/payouts/",
            body={"amount": amount, "destination": destination},
            idempotency_key=key,
        )

    def list_payouts(self, id: str) -> dict:
        """Retraits du compte (``{"object": "list", "data": [...]}``)."""
        self._client.assert_secret_key("connect.accounts.list_payouts")
        return self._client.get(f"{self._path}{id}/payouts/")

    def kyc_attestation(self, id: str, level: int, reference: str, attested_at: str) -> dict:
        """Compte géré uniquement — atteste le niveau de KYC (0 à 2) fait par la plateforme.

        ``reference`` est OPAQUE (``[A-Za-z0-9_.:-]``, 100 car. max) et sert de clé d'idempotence : rejouer
        la même référence ne change rien. N'y mettez jamais de nom, de numéro de pièce ni d'e-mail.
        ``attested_at`` est une date ISO 8601 ; une attestation plus ancienne que la courante est
        journalisée sans écraser l'état (rejeu hors ordre). Compte en mode réclamation : ``409 not_applicable``.
        """
        self._client.assert_secret_key("connect.accounts.kyc_attestation")
        body = {"level": level, "reference": reference, "attested_at": attested_at}
        return self._client.post(f"{self._path}{id}/kyc-attestation/", body=body)

    def suspend(self, id: str, reason: str = "") -> dict:
        """Compte géré uniquement — gèle le marchand (encaissements et retraits bloqués). Idempotent."""
        self._client.assert_secret_key("connect.accounts.suspend")
        return self._client.post(
            f"{self._path}{id}/suspend/", body={"reason": reason} if reason else {}
        )

    def resume(self, id: str) -> dict:
        """Compte géré uniquement — lève le gel posé par ``suspend``."""
        self._client.assert_secret_key("connect.accounts.resume")
        return self._client.post(f"{self._path}{id}/resume/")

    def stats(self, id: str, since: str | None = None, until: str | None = None) -> dict:
        """Chiffres agrégés d'un compte (encaissé, retenu, disponible, commissions, retraits).

        ``since``/``until`` : dates ``AAAA-MM-JJ`` (bornes incluses, facultatives). Lecture seule, aucune
        donnée de payeur.
        """
        self._client.assert_secret_key("connect.accounts.stats")
        params = {"from": since, "to": until}
        return self._client.get(
            f"{self._path}{id}/stats/", params={k: v for k, v in params.items() if v}
        )

    def list_destinations(self, id: str) -> dict:
        """Destinations de retrait enregistrées pour ce compte (``{"object": "list", "data": [...]}``)."""
        self._client.assert_secret_key("connect.accounts.list_destinations")
        return self._client.get(f"{self._path}{id}/destinations/")

    def create_destination(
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
        """Ajoute (ou remplace) la destination de retrait de ce type pour le compte.

        Mobile Money : ``phone_number`` au format international (ex. ``+24106000000``). Carte : uniquement
        le jeton du processeur (``card_token``), le titulaire et les 4 derniers chiffres — jamais un numéro
        complet ni un cryptogramme (refusé explicitement par le backend).
        """
        self._client.assert_secret_key("connect.accounts.create_destination")
        body = {
            "kind": kind,
            "phone_number": phone_number,
            "card_token": card_token,
            "card_holder": card_holder,
            "card_last4": card_last4,
            "is_default": is_default,
        }
        return self._client.post(f"{self._path}{id}/destinations/", body=body)

    def delete_destination(self, id: str, destination_id: str) -> None:
        """Retire une destination de retrait (``destination_id`` au format ``dst_…``)."""
        self._client.assert_secret_key("connect.accounts.delete_destination")
        return self._client.delete(f"{self._path}{id}/destinations/{destination_id}/")


class ConnectPayoutKinds(BaseResource):
    """``client.connect.payout_kinds`` — types de retrait proposés par Sangho et leur disponibilité."""

    def list(self) -> dict:
        self._client.assert_secret_key("connect.payout_kinds.list")
        return self._client.get("/connect/payout-kinds/")


class ConnectStats(BaseResource):
    """``client.connect.stats`` — chiffres agrégés de TOUTE la plateforme (lecture seule, sans donnée de payeur)."""

    def retrieve(self, since: str | None = None, until: str | None = None) -> dict:
        """``since``/``until`` : dates ``AAAA-MM-JJ`` (bornes incluses, facultatives)."""
        self._client.assert_secret_key("connect.stats.retrieve")
        params = {"from": since, "to": until}
        return self._client.get("/connect/stats/", params={k: v for k, v in params.items() if v})


class ConnectPayments(BaseResource):
    """``client.connect.payments`` — instructions sur un paiement avec répartition (``cpay_…``).

    Evangzat (la plateforme) DÉCIDE, Sangho EXÉCUTE : libérer, rembourser, geler. Création : ``checkout_sessions.create(…, connect={…})``.
    Montants renvoyés en chaînes décimales.
    """

    _path = "/connect/payments/"

    def retrieve(self, id: str) -> dict:
        """Lit le paiement : mode (``escrow`` / ``instant``), montants, commission, état."""
        self._client.assert_secret_key("connect.payments.retrieve")
        return self._client.get(f"{self._path}{id}/")

    def release(
        self,
        id: str,
        *,
        delivery_account: str | None = None,
        delivery_commission=None,
        commission=None,
        idempotency_key: str,
    ) -> dict:
        """Libère les fonds bloqués (ou gelés) au vendeur, commission retenue. Idempotent ; ``funds.released``.

        Sans argument : répartition fixée à la création du paiement. Avec ``delivery_account`` (compte
        Connect du livreur partenaire, connu seulement à la livraison) : les frais de livraison lui sont
        transférés avant la libération, avec sa propre commission (``delivery_commission``) ; ``commission``
        permet d'ajuster la commission plateforme à cette occasion.
        """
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
        return self._client.post(f"{self._path}{id}/release/", body=body, idempotency_key=key)

    def refund(
        self, id: str, scope: str, amount=None, reason: str = "", *, idempotency_key: str
    ) -> dict:
        """Rembourse le client. ``scope`` : ``product`` (livraison conservée), ``full`` (produit + livraison, reprise des frais déjà versés),
        ``amount`` (montant libre, ``amount`` requis)."""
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
        return self._client.post(f"{self._path}{id}/refund/", body=body, idempotency_key=key)

    def freeze(self, id: str, *, idempotency_key: str | None = None) -> dict:
        """Bloqué → gelé (litige) ; ``funds.frozen``."""
        self._client.assert_secret_key("connect.payments.freeze")
        return self._client.post(
            f"{self._path}{id}/freeze/", body={}, idempotency_key=idempotency_key
        )

    def unfreeze(self, id: str, *, idempotency_key: str | None = None) -> dict:
        """Gelé → bloqué ; ``funds.unfrozen``."""
        self._client.assert_secret_key("connect.payments.unfreeze")
        return self._client.post(
            f"{self._path}{id}/unfreeze/", body={}, idempotency_key=idempotency_key
        )

    def simulate_payment(self, id: str) -> dict:
        """Sandbox uniquement : simule l'encaissement du paiement."""
        self._client.assert_secret_key("connect.payments.simulate_payment")
        return self._client.post(f"{self._path}{id}/simulate-payment/", body={})


class Connect(BaseResource):
    def __init__(self, client) -> None:
        super().__init__(client)
        self.accounts = ConnectAccounts(client)
        self.payments = ConnectPayments(client)
        self.payout_kinds = ConnectPayoutKinds(client)
        self.stats = ConnectStats(client)
