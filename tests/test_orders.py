"""Tests for the Orders API."""
import pytest
from fastapi.testclient import TestClient


def _create_order(client, headers, warehouse_id, product_id, order_type="IN"):
    return client.post(
        "/api/orders",
        json={
            "order_type": order_type,
            "warehouse_id": warehouse_id,
            "notes": "Test order",
            "items": [{"product_id": product_id, "quantity": 10, "unit_price": "9.99"}],
        },
        headers=headers,
    )


class TestOrderCreation:
    def test_create_inbound_order(self, client: TestClient, auth_headers, product, warehouse):
        resp = _create_order(client, auth_headers, warehouse["id"], product["id"])
        assert resp.status_code == 201
        data = resp.json()
        assert data["order_type"] == "IN"
        assert data["status"] == "PENDING"
        assert len(data["items"]) == 1
        assert data["reference_number"] is not None

    def test_create_outbound_order(self, client: TestClient, auth_headers, product, warehouse):
        resp = _create_order(client, auth_headers, warehouse["id"], product["id"], "OUT")
        assert resp.status_code == 201
        assert resp.json()["order_type"] == "OUT"

    def test_create_order_with_invalid_product(self, client: TestClient, auth_headers, warehouse):
        resp = client.post(
            "/api/orders",
            json={
                "order_type": "IN",
                "warehouse_id": warehouse["id"],
                "items": [{"product_id": 99999, "quantity": 1, "unit_price": "1.00"}],
            },
            headers=auth_headers,
        )
        assert resp.status_code == 404

    def test_create_order_with_no_items_fails(self, client: TestClient, auth_headers, warehouse):
        resp = client.post(
            "/api/orders",
            json={"order_type": "IN", "warehouse_id": warehouse["id"], "items": []},
            headers=auth_headers,
        )
        assert resp.status_code == 422  # Pydantic validation


class TestOrderRead:
    def test_list_orders(self, client: TestClient, auth_headers, product, warehouse):
        _create_order(client, auth_headers, warehouse["id"], product["id"])
        resp = client.get("/api/orders", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["total"] >= 1

    def test_get_order_by_id(self, client: TestClient, auth_headers, product, warehouse):
        created = _create_order(client, auth_headers, warehouse["id"], product["id"]).json()
        resp = client.get(f"/api/orders/{created['id']}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == created["id"]

    def test_get_nonexistent_order(self, client: TestClient, auth_headers):
        resp = client.get("/api/orders/99999", headers=auth_headers)
        assert resp.status_code == 404


class TestOrderStatusTransitions:
    def test_pending_to_processing(self, client: TestClient, auth_headers, product, warehouse):
        order = _create_order(client, auth_headers, warehouse["id"], product["id"]).json()
        resp = client.put(
            f"/api/orders/{order['id']}/status",
            json={"status": "PROCESSING"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "PROCESSING"

    def test_processing_to_completed_updates_inventory(
        self, client: TestClient, auth_headers, stocked_inventory, product, warehouse
    ):
        # Create outbound order for 30 units
        order_resp = client.post(
            "/api/orders",
            json={
                "order_type": "OUT",
                "warehouse_id": warehouse["id"],
                "items": [{"product_id": product["id"], "quantity": 30, "unit_price": "9.99"}],
            },
            headers=auth_headers,
        )
        assert order_resp.status_code == 201
        order = order_resp.json()

        # PENDING → PROCESSING
        client.put(f"/api/orders/{order['id']}/status", json={"status": "PROCESSING"}, headers=auth_headers)
        # PROCESSING → COMPLETED (should reduce stock from 100 to 70)
        resp = client.put(f"/api/orders/{order['id']}/status", json={"status": "COMPLETED"}, headers=auth_headers)
        assert resp.status_code == 200

        # Check inventory
        inv_resp = client.get(f"/api/inventory/{warehouse['id']}", headers=auth_headers)
        items = inv_resp.json()["items"]
        assert any(i["quantity"] == 70 for i in items)

    def test_invalid_transition_raises_400(self, client: TestClient, auth_headers, product, warehouse):
        order = _create_order(client, auth_headers, warehouse["id"], product["id"]).json()
        # PENDING → COMPLETED is invalid (must go through PROCESSING)
        resp = client.put(
            f"/api/orders/{order['id']}/status",
            json={"status": "COMPLETED"},
            headers=auth_headers,
        )
        assert resp.status_code == 400

    def test_cancel_pending_order(self, client: TestClient, auth_headers, product, warehouse):
        order = _create_order(client, auth_headers, warehouse["id"], product["id"]).json()
        resp = client.put(
            f"/api/orders/{order['id']}/status",
            json={"status": "CANCELLED"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "CANCELLED"


class TestOrderDeletion:
    def test_delete_pending_order(self, client: TestClient, auth_headers, product, warehouse):
        order = _create_order(client, auth_headers, warehouse["id"], product["id"]).json()
        resp = client.delete(f"/api/orders/{order['id']}", headers=auth_headers)
        assert resp.status_code == 204

    def test_cannot_delete_completed_order(self, client: TestClient, auth_headers, stocked_inventory, product, warehouse):
        # Create and complete an inbound order
        order = _create_order(client, auth_headers, warehouse["id"], product["id"]).json()
        client.put(f"/api/orders/{order['id']}/status", json={"status": "PROCESSING"}, headers=auth_headers)
        client.put(f"/api/orders/{order['id']}/status", json={"status": "COMPLETED"}, headers=auth_headers)
        resp = client.delete(f"/api/orders/{order['id']}", headers=auth_headers)
        assert resp.status_code == 400
