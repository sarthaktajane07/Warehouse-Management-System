"""Pytest configuration and shared fixtures."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.user import User, UserRole
from app.utils.auth import hash_password

# ── In-memory SQLite engine for tests ──────────────────────────────────────────
TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function", autouse=True)
def setup_database():
    """Create tables before each test, drop after."""
    from app.models import user, product, warehouse, inventory, order, transaction  # noqa: F401
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db():
    """Direct DB session for test assertions."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


# ── Helper: seed users ─────────────────────────────────────────────────────────
def _create_user(db, name: str, email: str, password: str, role: UserRole) -> User:
    user = User(
        name=name,
        email=email,
        hashed_password=hash_password(password),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _get_token(client: TestClient, email: str, password: str) -> str:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest.fixture()
def admin_user(db):
    return _create_user(db, "Admin User", "admin@wms.com", "AdminPass1", UserRole.ADMIN)


@pytest.fixture()
def manager_user(db):
    return _create_user(db, "Manager User", "manager@wms.com", "ManagerPass1", UserRole.MANAGER)


@pytest.fixture()
def staff_user(db):
    return _create_user(db, "Staff User", "staff@wms.com", "StaffPass1", UserRole.STAFF)


@pytest.fixture()
def admin_token(client, admin_user):
    return _get_token(client, "admin@wms.com", "AdminPass1")


@pytest.fixture()
def manager_token(client, manager_user):
    return _get_token(client, "manager@wms.com", "ManagerPass1")


@pytest.fixture()
def staff_token(client, staff_user):
    return _get_token(client, "staff@wms.com", "StaffPass1")


@pytest.fixture()
def auth_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture()
def manager_headers(manager_token):
    return {"Authorization": f"Bearer {manager_token}"}


@pytest.fixture()
def staff_headers(staff_token):
    return {"Authorization": f"Bearer {staff_token}"}


# ── Seeded data fixtures ───────────────────────────────────────────────────────
@pytest.fixture()
def product(client, auth_headers):
    resp = client.post(
        "/api/products",
        json={
            "name": "Test Widget",
            "sku": "TW-001",
            "category": "Electronics",
            "unit": "pcs",
            "price": "9.99",
            "description": "A test widget",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture()
def warehouse(client, auth_headers):
    resp = client.post(
        "/api/warehouses",
        json={
            "name": "Test Warehouse",
            "location": "123 Test St, Chicago",
            "capacity": 1000,
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture()
def second_warehouse(client, auth_headers):
    resp = client.post(
        "/api/warehouses",
        json={
            "name": "Secondary Warehouse",
            "location": "456 Test Ave, Dallas",
            "capacity": 500,
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture()
def stocked_inventory(client, auth_headers, product, warehouse):
    """Add 100 units of product to warehouse."""
    resp = client.post(
        "/api/inventory/stock-in",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse["id"],
            "quantity": 100,
            "low_stock_threshold": 10,
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200
    return resp.json()
