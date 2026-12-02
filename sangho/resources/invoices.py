from __future__ import annotations

from sangho._base import BaseResource


class InvoiceSettings(BaseResource):
    """``client.invoices.settings`` — réglages de facturation de l'application (numérotation, délais,
    page de paiement personnalisable, relances automatiques)."""

    _path = "/invoices/settings/"

    def retrieve(self) -> dict:
        self._client.assert_secret_key("invoices.settings.retrieve")
        return self._client.get(self._path)

    def update(self, **payloads) -> dict:
        """Champs modifiables : ``number_prefix``, ``next_number``, ``default_due_days``,
        ``default_tax_rate``, ``default_terms``, ``default_notes``, ``auto_send_on_create``,
        ``payment_link_enabled``, ``show_qr_code``, ``payment_session_ttl_minutes``, ``success_url``,
        ``cancel_url``, ``custom_payment_url`` (page de paiement personnalisée, variables
        ``{invoice_id} {invoice_number} {reference} {amount} {currency} {token}`` ; vide = page Sangho),
        ``allow_payment_after_due``, ``late_payment_grace_days``, ``reminders_enabled``,
        ``reminder_days_before``, ``reminder_days_after`` (listes de jours).
        """
        self._client.assert_secret_key("invoices.settings.update")
        return self._client.patch(self._path, body=payloads)


class Invoices(BaseResource):
    _path = "/invoices/"

    def __init__(self, client) -> None:
        super().__init__(client)
        self.settings = InvoiceSettings(client)

    def list(self, **criteria) -> dict:
        """Filtres : ``customer``, ``reference``, ``status``, ``currency``, ``due_date_before``,
        ``due_date_after``."""
        self._client.assert_secret_key("invoices.list")
        return self._client.get(self._path, params=criteria or None)

    def retrieve(self, id: str) -> dict:
        self._client.assert_secret_key("invoices.retrieve")
        return self._client.get(f"{self._path}{id}/")

    def create(
        self, customer: str | None = None, *, idempotency_key: str | None = None, **opts
    ) -> dict:
        """``customer`` (ID ``cust_…``) est facultatif : sans lui, fournissez ``client_name`` (ou
        ``client_firstname``/``client_lastname``) pour un destinataire non enregistré — ``client_email``,
        ``client_phone``, ``client_address`` et ``save_customer=True`` (pour l'enregistrer comme client)
        sont alors disponibles. ``line_items`` est requis. Autres options : ``currency``, ``tax_rate``,
        ``discount_amount``, ``due_date``/``due_in_days``, ``description``, ``terms``, ``footer``,
        ``issuer_name``, ``issuer_lines``, ``issuer_logo`` (data-URI base64), ``invoice_number``,
        ``reference``, ``status`` (``draft``/``open``), ``send_immediately``, ``payment_settings``
        (surcharges de paiement propres à cette facture, dont ``custom_payment_url``).
        """
        self._client.assert_secret_key("invoices.create")
        body = dict(opts)
        if customer is not None:
            body["customer"] = customer
        return self._client.post(self._path, body=body, idempotency_key=idempotency_key)

    def update(self, id: str, **payloads) -> dict:
        """Brouillon uniquement. Mêmes champs que ``create``, plus ``remove_issuer_logo`` (retire le logo
        propre à la facture)."""
        self._client.assert_secret_key("invoices.update")
        return self._client.patch(f"{self._path}{id}/", body=payloads)

    def delete(self, id: str) -> None:
        self._client.assert_secret_key("invoices.delete")
        return self._client.delete(f"{self._path}{id}/")

    def send_invoice(self, id: str, to: str | None = None) -> dict:
        """Ouvre la facture (``draft`` → ``open``) et l'envoie par e-mail ; renvoi possible si déjà ouverte.
        ``to`` : destinataire (défaut : e-mail du client)."""
        self._client.assert_secret_key("invoices.send_invoice")
        return self._client.post(f"{self._path}{id}/send/", body={"to": to} if to else {})

    def remind(self, id: str, to: str | None = None) -> dict:
        """Relance manuelle par e-mail. ``to`` : destinataire (défaut : e-mail du client)."""
        self._client.assert_secret_key("invoices.remind")
        return self._client.post(f"{self._path}{id}/remind/", body={"to": to} if to else {})

    def pay(self, id: str, **payloads) -> dict:
        """Enregistre un règlement hors ligne (total ou partiel). Sans ``amount`` : solde restant.
        ``method`` (``cash``, ``bank_transfer``, ``check``, ``mobile_money``…), ``note``, ``reference``
        (idempotent : un même ``reference`` n'est appliqué qu'une fois)."""
        self._client.assert_secret_key("invoices.pay")
        return self._client.post(f"{self._path}{id}/pay/", body=payloads)

    def void(self, id: str) -> dict:
        self._client.assert_secret_key("invoices.void")
        return self._client.post(f"{self._path}{id}/void/")

    def mark_uncollectible(self, id: str) -> dict:
        self._client.assert_secret_key("invoices.mark_uncollectible")
        return self._client.post(f"{self._path}{id}/mark-uncollectible/")

    def duplicate(self, id: str) -> dict:
        """Copie la facture en brouillon."""
        self._client.assert_secret_key("invoices.duplicate")
        return self._client.post(f"{self._path}{id}/duplicate/")

    def rotate_link(self, id: str) -> dict:
        """Régénère le lien de paiement / QR code Sangho de la facture ; l'ancien cesse de fonctionner."""
        self._client.assert_secret_key("invoices.rotate_link")
        return self._client.post(f"{self._path}{id}/rotate-link/")

    def get_pdf_url(self, id: str) -> dict:
        """URL signée et temporaire du PDF déjà généré : ``{"url", "expires_at"}``."""
        self._client.assert_secret_key("invoices.get_pdf_url")
        return self._client.get(f"{self._path}{id}/pdf/")

    def options(self) -> dict:
        return self._client.options(self._path)
