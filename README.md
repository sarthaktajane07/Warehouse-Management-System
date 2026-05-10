# 📦 Warehouse Management System (WMS)

A production-ready **Warehouse Management System** built with Python 3.11+, FastAPI, SQLAlchemy, and JWT authentication. Supports multi-warehouse inventory tracking, order lifecycle management, and comprehensive reporting.

---

## 1. Project Overview

The WMS provides a RESTful API for managing:
- **Products** — SKU-based catalog with soft-delete
- **Warehouses** — Multiple physical locations with capacity tracking
- **Inventory** — Real-time stock levels per product per warehouse, with low-stock alerts
- **Orders** — Inbound (purchase) and outbound (sales) orders with a state-machine lifecycle
- **Transactions** — Full audit trail of every inventory movement
- **Reports** — Stock summaries, low-stock alerts, transaction history, and order analytics

---

## 2. Architecture Diagram (ASCII)

```
┌────────────────────────────────────────────────────────────────────┐
│                         WMS API (FastAPI)                          │
│                                                                    │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌──────┐  ┌───────┐  │
│  │  /auth   │  │/products │  │/warehouses│  │/inv  │  │/orders│  │
│  └────┬─────┘  └────┬─────┘  └─────┬─────┘  └──┬───┘  └───┬───┘  │
│       │             │              │             │          │       │
│  ┌────▼─────────────▼──────────────▼─────────────▼──────────▼──┐  │
│  │                    Services Layer                             │  │
│  │  inventory_service  │  order_service  │  report_service       │  │
│  └────────────────────────────────┬──────────────────────────────┘  │
│                                   │                                  │
│  ┌────────────────────────────────▼──────────────────────────────┐  │
│  │              SQLAlchemy ORM (Models)                          │  │
│  │  User │ Product │ Warehouse │ Inventory │ Order │ Transaction  │  │
│  └────────────────────────────────┬──────────────────────────────┘  │
│                                   │                                  │
│  ┌────────────────────────────────▼──────────────────────────────┐  │
│  │                   SQLite (WAL mode)                           │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                                    │
│  ┌────────────────────────────────────────────────────────────┐   │
│  │  Auth Middleware: JWT (PyJWT) + Role-Based Access Control   │   │
│  └────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────┘
```

---

## 3. Tech Stack

| Layer        | Technology                        |
|--------------|-----------------------------------|
| Framework    | FastAPI 0.111                     |
| Language     | Python 3.11+                      |
| Database     | SQLite (WAL mode)                 |
| ORM          | SQLAlchemy 2.0 (mapped_column)    |
| Validation   | Pydantic v2                       |
| Auth         | PyJWT + bcrypt                    |
| Testing      | Pytest + FastAPI TestClient       |
| Server       | Uvicorn                           |

---

## 4. Local Setup Instructions

### Prerequisites
- Python 3.11 or higher
- `pip` and `venv`

### Step-by-step

```bash
# 1. Clone / navigate to the project
cd wms

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate       # macOS/Linux
# .venv\Scripts\activate        # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your .env file
cp .env.example .env
# Edit .env and set a strong SECRET_KEY (min 32 chars)

# 5. Start the server
python run.py
# OR
uvicorn app.main:app --reload

# 6. Open the auto-generated Swagger UI
open http://localhost:8000/docs
```

The database (`wms.db`) is created automatically on first startup.

---

## 5. API Endpoints

### Authentication

| Method | Endpoint            | Description               | Auth Required |
|--------|---------------------|---------------------------|---------------|
| POST   | `/api/auth/register` | Register a new user       | No            |
| POST   | `/api/auth/login`    | Login and get JWT token   | No            |

### Products

| Method | Endpoint                | Description                   | Min Role   |
|--------|-------------------------|-------------------------------|------------|
| GET    | `/api/products`          | List products (paginated)     | Any        |
| POST   | `/api/products`          | Create product                | Manager    |
| GET    | `/api/products/{id}`     | Get product by ID             | Any        |
| PUT    | `/api/products/{id}`     | Update product                | Manager    |
| DELETE | `/api/products/{id}`     | Soft-delete product           | Manager    |

### Warehouses

| Method | Endpoint                   | Description               | Min Role   |
|--------|----------------------------|---------------------------|------------|
| GET    | `/api/warehouses`           | List warehouses           | Any        |
| POST   | `/api/warehouses`           | Create warehouse          | Manager    |
| GET    | `/api/warehouses/{id}`      | Get warehouse by ID       | Any        |
| PUT    | `/api/warehouses/{id}`      | Update warehouse          | Manager    |
| DELETE | `/api/warehouses/{id}`      | Soft-delete warehouse     | Admin      |

### Inventory

| Method | Endpoint                        | Description                       | Min Role   |
|--------|---------------------------------|-----------------------------------|------------|
| GET    | `/api/inventory`                 | All inventory records             | Any        |
| POST   | `/api/inventory/stock-in`        | Add stock                         | Manager    |
| POST   | `/api/inventory/stock-out`       | Remove stock                      | Manager    |
| POST   | `/api/inventory/transfer`        | Transfer between warehouses       | Manager    |
| GET    | `/api/inventory/low-stock`       | Low stock alerts                  | Any        |
| GET    | `/api/inventory/{warehouse_id}`  | Inventory in specific warehouse   | Any        |

### Orders

| Method | Endpoint                    | Description                          | Min Role   |
|--------|-----------------------------|--------------------------------------|------------|
| GET    | `/api/orders`                | List orders (filterable)             | Any        |
| POST   | `/api/orders`                | Create order                         | Any        |
| GET    | `/api/orders/{id}`           | Get order by ID                      | Any        |
| PUT    | `/api/orders/{id}/status`    | Update order status                  | Manager    |
| DELETE | `/api/orders/{id}`           | Delete PENDING/CANCELLED order       | Manager    |

### Reports

| Method | Endpoint                         | Description                          |
|--------|----------------------------------|--------------------------------------|
| GET    | `/api/reports/stock-summary`      | Current stock levels (paginated)     |
| GET    | `/api/reports/low-stock`          | Products below threshold             |
| GET    | `/api/reports/transactions`       | Transaction history with date filter |
| GET    | `/api/reports/orders-summary`     | Order counts by status               |

---

## 6. Environment Variables

| Variable                      | Default                        | Description                              |
|-------------------------------|--------------------------------|------------------------------------------|
| `APP_NAME`                    | `Warehouse Management System`  | Application display name                 |
| `APP_VERSION`                 | `1.0.0`                        | API version                              |
| `DEBUG`                       | `false`                        | Enable debug mode and SQL echo           |
| `SECRET_KEY`                  | *(required)*                   | JWT signing secret (min 32 chars)        |
| `ALGORITHM`                   | `HS256`                        | JWT algorithm                            |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60`                           | Token TTL in minutes                     |
| `DATABASE_URL`                | `sqlite:///./wms.db`           | SQLAlchemy database URL                  |
| `DEFAULT_LOW_STOCK_THRESHOLD` | `10`                           | Default low-stock alert level            |
| `DEFAULT_PAGE_SIZE`           | `20`                           | Default items per page                   |
| `MAX_PAGE_SIZE`               | `100`                          | Maximum items per page                   |

---

## 7. Running Tests

```bash
# Activate virtualenv
source .venv/bin/activate

# Run all tests with verbose output
python -m pytest tests/ -v

# Run a specific test file
python -m pytest tests/test_inventory.py -v

# Run with coverage
pip install pytest-cov
python -m pytest tests/ --cov=app --cov-report=term-missing
```

Tests use an **in-memory SQLite** database, so no cleanup is needed between runs.

---

## 8. Sample API Requests (curl)

### Register & Login
```bash
# Register
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Admin User","email":"admin@wms.com","password":"AdminPass1","role":"admin"}'

# Login
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@wms.com","password":"AdminPass1"}'
# → save the access_token as TOKEN
```

### Create Product
```bash
curl -X POST http://localhost:8000/api/products \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Widget A","sku":"WGT-001","category":"Electronics","unit":"pcs","price":"9.99"}'
```

### Create Warehouse & Stock In
```bash
# Create warehouse
curl -X POST http://localhost:8000/api/warehouses \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Main Warehouse","location":"123 Industrial Blvd","capacity":5000}'

# Stock in 200 units
curl -X POST http://localhost:8000/api/inventory/stock-in \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"product_id":1,"warehouse_id":1,"quantity":200,"low_stock_threshold":20}'
```

### Create & Complete an Outbound Order
```bash
# Create order
curl -X POST http://localhost:8000/api/orders \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"order_type":"OUT","warehouse_id":1,"items":[{"product_id":1,"quantity":50,"unit_price":"9.99"}]}'

# Advance to PROCESSING
curl -X PUT http://localhost:8000/api/orders/1/status \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"PROCESSING"}'

# Complete (auto-deducts inventory)
curl -X PUT http://localhost:8000/api/orders/1/status \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"COMPLETED"}'
```

### Transfer Stock Between Warehouses
```bash
curl -X POST http://localhost:8000/api/inventory/transfer \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"product_id":1,"from_warehouse_id":1,"to_warehouse_id":2,"quantity":30}'
```

### Get Reports
```bash
curl http://localhost:8000/api/reports/stock-summary -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/api/reports/low-stock -H "Authorization: Bearer $TOKEN"
curl "http://localhost:8000/api/reports/transactions?start_date=2024-01-01T00:00:00" \
  -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/api/reports/orders-summary -H "Authorization: Bearer $TOKEN"
```

---

## 9. Database Schema

```
┌──────────────────────────────────────────────────────────────────────┐
│  USERS                    PRODUCTS                WAREHOUSES          │
│  ─────────                ────────                ──────────          │
│  id (PK)                  id (PK)                 id (PK)             │
│  name                     name                    name (UNIQUE)       │
│  email (UNIQUE)           sku (UNIQUE)            location            │
│  hashed_password          category                capacity            │
│  role                     unit                    description         │
│  is_active                price                   is_active           │
│  created_at               description                                 │
│                           is_active                                   │
│                                                                        │
│  INVENTORY                ORDERS                  ORDER_ITEMS         │
│  ─────────                ──────                  ───────────         │
│  id (PK)                  id (PK)                 id (PK)             │
│  product_id (FK→products) order_type              order_id (FK→orders)│
│  warehouse_id (FK→whs)    status                  product_id (FK)     │
│  quantity                 created_by (FK→users)   quantity            │
│  low_stock_threshold      warehouse_id (FK→whs)   unit_price          │
│  UNIQUE(product,whs)      notes                                        │
│                           reference_number (UQ)                       │
│                           created_at                                  │
│                           updated_at                                  │
│                                                                        │
│  TRANSACTIONS                                                          │
│  ────────────                                                          │
│  id (PK)                                                               │
│  product_id (FK→products)                                             │
│  warehouse_id (FK→warehouses)                                          │
│  order_id (FK→orders, nullable)                                        │
│  user_id (FK→users)                                                    │
│  transaction_type  [STOCK_IN|OUT|TRANSFER_IN|OUT|ORDER_IN|OUT|ADJ]    │
│  quantity  (positive=in, negative=out)                                 │
│  notes                                                                 │
│  reference                                                             │
│  timestamp                                                             │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 10. Future Improvements

| Area              | Improvement                                                     |
|-------------------|-----------------------------------------------------------------|
| **Database**      | Migrate to PostgreSQL for production; add Alembic migrations    |
| **Auth**          | Add refresh tokens, token revocation (Redis blacklist)          |
| **Performance**   | Add Redis caching for stock summaries and report queries        |
| **Async**         | Convert to async SQLAlchemy + async endpoints for throughput    |
| **Observability** | Integrate OpenTelemetry tracing and Prometheus metrics          |
| **Notifications** | Low-stock webhook/email alerts via Celery + SMTP                |
| **Multi-tenancy** | Add organisation/tenant isolation for SaaS deployment           |
| **Barcode**       | Barcode/QR scanning integration for physical stock operations   |
| **CLI**           | Expand Typer CLI for seed data, migrations, and admin tasks     |
| **Frontend**      | React/Next.js dashboard consuming the REST API                  |
| **Docker**        | Dockerfile + docker-compose for one-command deployment          |
| **CI/CD**         | GitHub Actions pipeline with linting, testing, and deployment   |
