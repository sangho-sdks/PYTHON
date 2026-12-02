"""Tests d'intégration — Invoices"""

import pytest

from sangho import SanghoNotFoundError

pytestmark = pytest.mark.integration


LINE_ITEMS = [{"name": "Consultation", "unit_amount": 20000, "quantity": 1}]


@pytest.fixture(scope="module")
def draft_invoice(client, test_customer):
    invoice = client.invoices.create(customer=test_customer["id"], line_items=LINE_ITEMS)
    yield invoice
    try:
        client.invoices.delete(invoice["id"])
    except Exception:
        pass


class TestInvoicesIntegration:
    def test_create_invoice(self, client, test_customer):
        invoice = client.invoices.create(customer=test_customer["id"], line_items=LINE_ITEMS)
        assert invoice["id"]
        assert invoice["amount_due"] == 20000
        assert invoice["customer"] == test_customer["id"]
        client.invoices.delete(invoice["id"])

    def test_create_invoice_without_customer_uses_client_name(self, client):
        invoice = client.invoices.create(
            line_items=LINE_ITEMS, client_name="Ada Lovelace", client_email="ada@example.com"
        )
        assert invoice["id"]
        assert invoice["customer_name"] == "Ada Lovelace"
        client.invoices.delete(invoice["id"])

    def test_retrieve_invoice(self, client, draft_invoice):
        retrieved = client.invoices.retrieve(draft_invoice["id"])
        assert retrieved["id"] == draft_invoice["id"]

    def test_list_invoices(self, client):
        result = client.invoices.list(page_size=5)
        assert "count" in result
        assert isinstance(result["data"], list)

    def test_duplicate_invoice(self, client, draft_invoice):
        copy = client.invoices.duplicate(draft_invoice["id"])
        assert copy["id"] != draft_invoice["id"]
        assert copy["status"] == "draft"
        client.invoices.delete(copy["id"])

    def test_void_invoice(self, client, test_customer):
        invoice = client.invoices.create(customer=test_customer["id"], line_items=LINE_ITEMS)
        voided = client.invoices.void(invoice["id"])
        assert voided.get("status") == "void"

    def test_settings_retrieve(self, client):
        settings = client.invoices.settings.retrieve()
        assert settings["object"] == "invoice_settings"

    def test_retrieve_nonexistent_raises(self, client):
        with pytest.raises(SanghoNotFoundError):
            client.invoices.retrieve("inv_doesnotexist000")
