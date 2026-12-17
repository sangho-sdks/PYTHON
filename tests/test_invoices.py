"""Factures : création sans client enregistré, cycle de vie (relance, duplication, lien), réglages."""

import json

import httpx
import pytest
import respx

from sangho import Sangho

BASE = "https://api.sangho.ga/v1"
INVOICE_ID = "inv_1"
LINE_ITEMS = [{"name": "Robe", "unit_amount": 15000, "quantity": 1}]


@pytest.fixture
def client():
    return Sangho("sk_test_abc123456789")


def body_of(route) -> dict:
    return json.loads(route.calls.last.request.content)


@respx.mock
def test_create_sans_client_enregistre(client):
    route = respx.post(f"{BASE}/invoices/").mock(
        return_value=httpx.Response(201, json={"id": INVOICE_ID, "object": "invoice"})
    )
    client.invoices.create(
        line_items=LINE_ITEMS,
        client_name="Ada Lovelace",
        client_email="ada@example.com",
        save_customer=True,
    )
    assert body_of(route) == {
        "line_items": LINE_ITEMS,
        "client_name": "Ada Lovelace",
        "client_email": "ada@example.com",
        "save_customer": True,
    }


@respx.mock
def test_create_avec_client_enregistre_et_idempotence(client):
    route = respx.post(f"{BASE}/invoices/").mock(
        return_value=httpx.Response(201, json={"id": INVOICE_ID})
    )
    client.invoices.create("cust_1", line_items=LINE_ITEMS, idempotency_key="inv-order-1")
    body = body_of(route)
    assert body["customer"] == "cust_1"
    assert route.calls.last.request.headers["Idempotency-Key"] == "inv-order-1"


@respx.mock
def test_send_et_remind_avec_destinataire(client):
    send_route = respx.post(f"{BASE}/invoices/{INVOICE_ID}/send/").mock(
        return_value=httpx.Response(200, json={"id": INVOICE_ID, "status": "open"})
    )
    remind_route = respx.post(f"{BASE}/invoices/{INVOICE_ID}/remind/").mock(
        return_value=httpx.Response(200, json={"id": INVOICE_ID})
    )
    client.invoices.send_invoice(INVOICE_ID, to="autre@example.com")
    client.invoices.remind(INVOICE_ID, to="autre@example.com")
    assert body_of(send_route) == {"to": "autre@example.com"}
    assert body_of(remind_route) == {"to": "autre@example.com"}


@respx.mock
def test_send_sans_destinataire_corps_vide(client):
    route = respx.post(f"{BASE}/invoices/{INVOICE_ID}/send/").mock(
        return_value=httpx.Response(200, json={"id": INVOICE_ID})
    )
    client.invoices.send_invoice(INVOICE_ID)
    assert body_of(route) == {}


@respx.mock
def test_pay_partiel(client):
    route = respx.post(f"{BASE}/invoices/{INVOICE_ID}/pay/").mock(
        return_value=httpx.Response(200, json={"id": INVOICE_ID, "status": "open"})
    )
    client.invoices.pay(INVOICE_ID, amount=5000, method="mobile_money", reference="pay-1")
    assert body_of(route) == {"amount": 5000, "method": "mobile_money", "reference": "pay-1"}


@respx.mock
def test_duplicate_et_rotate_link(client):
    dup_route = respx.post(f"{BASE}/invoices/{INVOICE_ID}/duplicate/").mock(
        return_value=httpx.Response(201, json={"id": "inv_2", "status": "draft"})
    )
    rotate_route = respx.post(f"{BASE}/invoices/{INVOICE_ID}/rotate-link/").mock(
        return_value=httpx.Response(
            200, json={"id": INVOICE_ID, "hosted_url": "https://pay.sangho.ga/x"}
        )
    )
    assert client.invoices.duplicate(INVOICE_ID)["id"] == "inv_2"
    assert dup_route.called
    assert client.invoices.rotate_link(INVOICE_ID)["hosted_url"].startswith("https://")
    assert rotate_route.called


@respx.mock
def test_settings_retrieve_et_update(client):
    get_route = respx.get(f"{BASE}/invoices/settings/").mock(
        return_value=httpx.Response(
            200, json={"object": "invoice_settings", "number_prefix": "INV-"}
        )
    )
    patch_route = respx.patch(f"{BASE}/invoices/settings/").mock(
        return_value=httpx.Response(
            200, json={"object": "invoice_settings", "custom_payment_url": "https://x.y/pay"}
        )
    )
    assert client.invoices.settings.retrieve()["number_prefix"] == "INV-"
    result = client.invoices.settings.update(custom_payment_url="https://x.y/pay")
    assert body_of(patch_route) == {"custom_payment_url": "https://x.y/pay"}
    assert result["custom_payment_url"] == "https://x.y/pay"
    assert get_route.called
