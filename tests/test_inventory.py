"""Tests for the Inventory API."""
import pytest
from fastapi.testclient import TestClient


class TestStockIn:
    def test_stock_in_creates_inventory(self, client: TestClient, auth_headers, product, warehouse):
        resp = client.post(
            "/api/inventory/stock-in",
            json={
                "product_id": product["id"],
                "warehouse_id": warehouse["id"],
                "quantity": 50,
                "low_stock_threshold": 5,
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["quantity"] == 50
        assert data["product_id"] == product["id"]
        assert data["warehouse_id"] == warehouse["id"]

    def test_stock_in_increments_existing(self, client: TestClient, auth_headers, stocked_inventory, product, warehouse):
        # stocked_inventory already has 100 units
        resp = client.post(
            "/api/inventory/stock-in",
            json={
                "product_id": product["id"],
                "warehouse_id": warehouse["id"],
                "quantity": 25,
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["quantity"] == 125

    def test_stock_in_invalid_product(self, client: TestClient, auth_headers, warehouse):
        resp = client.post(
            "/api/inventory/stock-in",
            json={"product_id": 99999, "warehouse_id": warehouse["id"], "quantity": 10},
            headers=auth_headers,
        )
        assert resp.status_code == 404

    def test_stock_in_requires_manager_role(self, client: TestClient, staff_headers, product, warehouse):
        resp = client.post(
            "/api/inventory/stock-in",
            json={"product_id": product["id"], "warehouse_id": warehouse["id"], "quantity": 10},
            headers=staff_headers,
        )
        assert resp.status_code == 403


class TestStockOut:
    def test_stock_out_decrements(self, client: TestClient, auth_headers, stocked_inventory, product, warehouse):
        resp = client.post(
            "/api/inventory/stock-out",
            json={"product_id": product["id"], "warehouse_id": warehouse["id"], "quantity": 30},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["quantity"] == 70

    def test_stock_out_insufficient_raises_400(self, client: TestClient, auth_headers, stocked_inventory, product, warehouse):
        resp = client.post(
            "/api/inventory/stock-out",
            json={"product_id": product["id"], "warehouse_id": warehouse["id"], "quantity": 9999},
            headers=auth_headers,
        )
        assert resp.status_code == 400
        assert "Insufficient" in resp.json()["detail"]

    def test_stock_out_nonexistent_product_raises_404(self, client: TestClient, auth_headers, warehouse):
        resp = client.post(
            "/api/inventory/stock-out",
            json={"product_id": 99999, "warehouse_id": warehouse["id"], "quantity": 1},
            headers=auth_headers,
        )
        assert resp.status_code == 404


class TestTransfer:
    def test_transfer_between_warehouses(
        self, client: TestClient, auth_headers, stocked_inventory, product, warehouse, second_warehouse
    ):
        resp = client.post(
            "/api/inventory/transfer",
            json={
                "product_id": product["id"],
                "from_warehouse_id": warehouse["id"],
                "to_warehouse_id": second_warehouse["id"],
                "quantity": 40,
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["source_quantity"] == 60
        assert data["destination_quantity"] == 40

    def test_transfer_to_same_warehouse_raises_400(
        self, client: TestClient, auth_headers, stocked_inventory, product, warehouse
    ):
        resp = client.post(
            "/api/inventory/transfer",
            json={
                "product_id": product["id"],
                "from_warehouse_id": warehouse["id"],
                "to_warehouse_id": warehouse["id"],
                "quantity": 10,
            },
            headers=auth_headers,
        )
        assert resp.status_code == 400
        assert "different" in resp.json()["detail"]

    def test_transfer_insufficient_raises_400(
        self, client: TestClient, auth_headers, stocked_inventory, product, warehouse, second_warehouse
    ):
        resp = client.post(
            "/api/inventory/transfer",
            json={
                "product_id": product["id"],
                "from_warehouse_id": warehouse["id"],
                "to_warehouse_id": second_warehouse["id"],
                "quantity": 999,
            },
            headers=auth_headers,
        )
        assert resp.status_code == 400


class TestLowStock:
    def test_low_stock_alert(self, client: TestClient, auth_headers, product, warehouse):
        # Add only 5 units with threshold of 10 → triggers low stock
        client.post(
            "/api/inventory/stock-in",
            json={
                "product_id": product["id"],
                "warehouse_id": warehouse["id"],
                "quantity": 5,
                "low_stock_threshold": 10,
            },
            headers=auth_headers,
        )
        resp = client.get("/api/inventory/low-stock", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["total"] >= 1

    def test_no_low_stock_when_adequate(self, client: TestClient, auth_headers, stocked_inventory):
        # stocked_inventory = 100 units, threshold = 10 → no alert
        resp = client.get("/api/inventory/low-stock", headers=auth_headers)
        assert resp.status_code == 200
        # 100 > 10, so should not be in low stock
        items = resp.json()["items"]
        for item in items:
            assert item["quantity"] <= item["low_stock_threshold"]
