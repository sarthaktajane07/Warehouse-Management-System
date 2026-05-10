# System Design Document — Warehouse Management System

## 1. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                                 │
│   Swagger UI  │  curl / Postman  │  Future: React Dashboard         │
└───────────────────────────┬─────────────────────────────────────────┘
                            │ HTTPS / REST
┌───────────────────────────▼─────────────────────────────────────────┐
│                     PRESENTATION LAYER                              │
│                   FastAPI (Uvicorn ASGI)                            │
│                                                                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │
│  │  /auth   │ │/products │ │/warehs.  │ │/inventory│ │ /orders  │ │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘ │
│                         ┌──────────┐                                │
│                         │ /reports │                                │
│                         └──────────┘                                │
│                                                                     │
│  Middleware: CORS, Global Exception Handler, JWT Validation         │
└───────────────────────────┬─────────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────────┐
│                     SERVICE LAYER                                   │
│                                                                     │
│  ┌─────────────────────┐ ┌──────────────┐ ┌───────────────────────┐│
│  │  inventory_service  │ │ order_service│ │    report_service     ││
│  │                     │ │              │ │                       ││
│  │ - stock_in()        │ │ - create()   │ │ - stock_summary()     ││
│  │ - stock_out()       │ │ - status()   │ │ - transaction_hist()  ││
│  │ - transfer()        │ │ - delete()   │ │ - orders_summary()    ││
│  │ - low_stock()       │ │              │ │                       ││
│  └─────────────────────┘ └──────────────┘ └───────────────────────┘│
└───────────────────────────┬─────────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────────┐
│                      DATA LAYER                                     │
│                                                                     │
│  SQLAlchemy ORM Models                                              │
│  ┌────────┐ ┌─────────┐ ┌────────────┐ ┌────────────┐ ┌────────┐  │
│  │  User  │ │ Product │ │  Warehouse │ │  Inventory │ │ Order  │  │
│  └────────┘ └─────────┘ └────────────┘ └────────────┘ └────────┘  │
│                              ┌────────────────────────────────────┐ │
│                              │         Transaction (ledger)       │ │
│                              └────────────────────────────────────┘ │
│                                                                     │
│  SQLite (WAL mode, Foreign keys ON)                                 │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 2. Component Breakdown

### Presentation Layer (Routers)
Each router maps HTTP endpoints to Python functions. Routers only handle:
- Request parsing and validation (Pydantic schemas)
- Calling the appropriate service function
- Returning serialized responses

All business logic is **strictly delegated to the service layer**.

### Service Layer
Contains all domain business logic, isolated from HTTP concerns:

| Service            | Responsibilities                                               |
|--------------------|----------------------------------------------------------------|
| `inventory_service`| Stock-in, stock-out, transfers, low-stock detection, ledger   |
| `order_service`    | Order creation, state-machine transitions, inventory side-effects |
| `report_service`   | Aggregated queries — stock summaries, transaction history      |

Services accept SQLAlchemy `Session` and Pydantic request models; they never touch FastAPI `Request`/`Response`.

### Data Layer (Models)
SQLAlchemy 2.0 mapped models with typed columns (`Mapped[...]`). All relationships are declared bidirectionally.

### Auth Layer
- **JWT** tokens are signed with HS256 using a secret from environment variables.
- **bcrypt** (cost factor ~12) is used for password hashing.
- Role hierarchy: `Admin > Manager > Staff`.
- Role checks use FastAPI dependency injection — a simple factory `require_roles(*roles)` returns a dependency callable.

---

## 3. Data Flow Examples

### Stock-In Operation
```
Client ─── POST /api/inventory/stock-in ──►
              Pydantic validates StockInRequest
              JWT decoded → current_user extracted
              role check: Manager or Admin
              inventory_service.stock_in() called:
                   1. Validate product is active
                   2. Validate warehouse is active
                   3. GET or CREATE Inventory row
                   4. inventory.quantity += request.quantity
                   5. INSERT Transaction(type=STOCK_IN, qty=+N)
                   6. db.commit()
              Return updated Inventory ──► Client
```

### Order Completion (Outbound)
```
Client ─── PUT /api/orders/{id}/status {status: COMPLETED} ──►
              JWT + Manager role check
              Load Order from DB
              Validate transition: PROCESSING → COMPLETED ✓
              For each OrderItem:
                  Load Inventory(product, warehouse)
                  Check inventory.qty >= item.qty
                  inventory.qty -= item.qty
                  INSERT Transaction(type=ORDER_OUT, qty=-N)
              order.status = COMPLETED
              db.commit()
              Return updated Order ──► Client
```

---

## 4. Design Decisions & Tradeoffs

### SQLite over PostgreSQL
**Decision:** Use SQLite with WAL mode.  
**Rationale:** Zero-dependency setup, perfect for development and small deployments. WAL mode provides concurrent read access.  
**Tradeoff:** Not suitable for multi-process horizontal scaling. Migrating to PostgreSQL requires changing only `DATABASE_URL`.

### Synchronous SQLAlchemy
**Decision:** Use synchronous SQLAlchemy sessions.  
**Rationale:** Simpler code, no async session management complexity for CRUD-heavy workloads.  
**Tradeoff:** Under extremely high concurrency, async would be more efficient. The architecture supports migrating to `AsyncSession` without changing business logic.

### JWT Stateless Auth
**Decision:** Stateless JWT tokens, no server-side session store.  
**Rationale:** Simplicity, horizontal scalability with no shared session state.  
**Tradeoff:** Tokens cannot be individually revoked until expiry. Mitigation: short TTL (60 min) + refresh token pattern for production.

### Service Layer Separation
**Decision:** All business logic lives in services, not routers or models.  
**Rationale:** Testability — services can be unit-tested without HTTP. Routers are thin and easily swappable.

### Soft Deletes for Products & Warehouses
**Decision:** `is_active` flag instead of physical deletion.  
**Rationale:** Products and warehouses may have historical inventory and transaction references. Hard-deleting them would break the audit trail.

### Transaction Ledger Pattern
**Decision:** Every inventory change writes an immutable `Transaction` row.  
**Rationale:** Full audit trail. Stock levels can be reconstructed by replaying transactions. Enables future event sourcing migration.

---

## 5. Scalability Considerations

### Vertical Scaling (current approach)
- SQLite performs well for single-instance deployments up to ~thousands of req/sec for read-heavy workloads.
- WAL mode allows concurrent readers with a single writer.

### Horizontal Scaling Path

```
Current:                     Future:
┌──────────┐                 ┌──────────┐ ┌──────────┐
│  FastAPI │                 │  FastAPI │ │  FastAPI │
│ + SQLite │  ──────────►   └─────┬────┘ └─────┬────┘
└──────────┘                      │             │
                           ┌──────▼─────────────▼──────┐
                           │     PostgreSQL (RDS/Cloud) │
                           └────────────────────────────┘
                                        │
                           ┌────────────▼──────────────┐
                           │  Redis (caching + sessions) │
                           └────────────────────────────┘
```

**Steps to scale:**
1. Replace `DATABASE_URL` with PostgreSQL URL
2. Add `asyncpg` driver and switch to `AsyncSession`
3. Add Redis for:
   - Stock summary caching (TTL 60s)
   - JWT blacklist for token revocation
   - Rate limiting
4. Deploy behind a load balancer (Nginx/ALB)
5. Add Celery for background tasks (email alerts, report generation)

### Database Indexing Strategy
All foreign keys, status fields, and timestamp columns are indexed:
- `Inventory(product_id, warehouse_id)` — UNIQUE composite
- `Transaction(timestamp, product_id, warehouse_id)` — for range queries
- `Order(status)`, `Product(sku)` — for filter queries

---

## 6. Security Approach

| Threat                     | Mitigation                                               |
|----------------------------|----------------------------------------------------------|
| Credential theft           | bcrypt (cost 12) password hashing                        |
| Token forgery              | HS256 JWT with 32+ char secret                           |
| Token replay               | Short expiry (60 min); add refresh tokens + blacklist    |
| Privilege escalation       | Role checks on every protected route via DI              |
| SQL injection              | SQLAlchemy parameterized queries (ORM)                   |
| Oversupply/oversell        | Atomic DB transactions; stock check before deduction     |
| Secrets in code            | All secrets via env vars; `.env` excluded from VCS       |
| CORS abuse                 | CORS middleware (tighten `allow_origins` in production)  |
| Mass assignment            | Pydantic `exclude_unset=True` on updates                 |
| Audit trail tampering      | Transactions are INSERT-only; no UPDATE/DELETE exposed   |

### Production Hardening Checklist
- [ ] Set `SECRET_KEY` to a 64-char random string
- [ ] Set `DEBUG=false`
- [ ] Restrict `CORS allow_origins` to your frontend domain
- [ ] Use HTTPS (TLS termination at reverse proxy)
- [ ] Enable rate limiting (e.g., `slowapi`)
- [ ] Run behind Nginx or AWS ALB
- [ ] Set up automated DB backups
- [ ] Enable structured JSON logging to a log aggregator (ELK/Datadog)
