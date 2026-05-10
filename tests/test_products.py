"""Tests for the Products API."""
import pytest
from fastapi.testclient import TestClient


class TestProductCreation:
    def test_create_product_success(self, client: TestClient, auth_headers):
        resp = client.post(
            "/api/products",
            json={
                "name": "Laptop Pro",
                "sku": "LP-001",
                "category": "Electronics",
                "unit": "pcs",
                "price": "999.99",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["sku"] == "LP-001"
        assert data["is_active"] is True

    def test_create_product_duplicate_sku(self, client: TestClient, auth_headers, product):
        resp = client.post(
            "/api/products",
            json={
                "name": "Duplicate SKU",
                "sku": product["sku"],  # reuse existing SKU
                "category": "Electronics",
                "unit": "pcs",
                "price": "1.00",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 409
        assert "already in use" in resp.json()["detail"]

    def test_create_product_sku_normalized_uppercase(self, client: TestClient, auth_headers):
        resp = client.post(
            "/api/products",
            json={
                "name": "Item",
                "sku": "lower-sku",  # lowercase
                "category": "General",
                "unit": "pcs",
                "price": "1.00",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 201
        assert resp.json()["sku"] == "LOWER-SKU"

    def test_create_product_requires_auth(self, client: TestClient):
        resp = client.post("/api/products", json={"name": "X", "sku": "X", "category": "X", "price": "1"})
        assert resp.status_code == 401

    def test_staff_cannot_create_product(self, client: TestClient, staff_headers):
        resp = client.post(
            "/api/products",
            json={"name": "Widget", "sku": "WG-999", "category": "Other", "unit": "pcs", "price": "5.00"},
            headers=staff_headers,
        )
        assert resp.status_code == 403


class TestProductRead:
    def test_list_products_paginated(self, client: TestClient, auth_headers, product):
        resp = client.get("/api/products?page=1&page_size=10", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] >= 1
        assert data["page"] == 1

    def test_get_product_by_id(self, client: TestClient, auth_headers, product):
        resp = client.get(f"/api/products/{product['id']}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == product["id"]

    def test_get_nonexistent_product_returns_404(self, client: TestClient, auth_headers):
        resp = client.get("/api/products/99999", headers=auth_headers)
        assert resp.status_code == 404

    def test_search_products_by_name(self, client: TestClient, auth_headers, product):
        resp = client.get("/api/products?search=Widget", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["total"] >= 1


class TestProductUpdate:
    def test_update_product_price(self, client: TestClient, auth_headers, product):
        resp = client.put(
            f"/api/products/{product['id']}",
            json={"price": "19.99"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert float(resp.json()["price"]) == 19.99

    def test_soft_delete_product(self, client: TestClient, auth_headers, product):
        # Delete
        resp = client.delete(f"/api/products/{product['id']}", headers=auth_headers)
        assert resp.status_code == 204

        # Should not appear in default active listing
        resp = client.get("/api/products", headers=auth_headers)
        ids = [p["id"] for p in resp.json()["items"]]
        assert product["id"] not in ids

    def test_delete_nonexistent_product(self, client: TestClient, auth_headers):
        resp = client.delete("/api/products/99999", headers=auth_headers)
        assert resp.status_code == 404
