# TenantFlow API — Multi-Tenant Project Management & Issue Tracking Backend

A production-grade, multi-tenant SaaS backend built with **Django**, **Django REST Framework (DRF)**, and **PostgreSQL**. Designed for strict tenant data isolation, concurrency-safe sequential issue tracking, fine-grained Role-Based Access Control (RBAC), and automated audit trails.

---

## System Architecture

```text
Client Request (Authorization: Bearer <JWT>, X-Tenant-ID: <UUID>)
       │
       ▼
┌─────────────────────┐
│  TenantMiddleware   │ ──► Validates JWT & User Membership ──► Sets ContextVar
└─────────────────────┘
       │
       ▼
┌─────────────────────┐
│  RBAC Permissions   │ ──► Checks Role (OWNER / ADMIN / MEMBER / VIEWER)
└─────────────────────┘
       │
       ▼
┌─────────────────────┐
│   Service Layer     │ ──► ACID Transactions + select_for_update() Locking
└─────────────────────┘
       │
       ▼
┌─────────────────────┐
│   TenantManager     │ ──► Auto-injects .filter(organization=active_tenant)
└─────────────────────┘
```

---

## Key Engineering Highlights

- **Bulletproof Multi-Tenancy & Data Isolation:** Uses a shared-database, shared-schema architecture powered by Python `contextvars`, custom `TenantMiddleware`, and a custom `TenantManager` to automatically scope every ORM query to the active organization—eliminating accidental cross-tenant data leaks.
- **Concurrency-Safe Sequential Ticket Keys:** Implements database transactions (`transaction.atomic()`) and row-level locking (`select_for_update()`) to safely generate sequential project issue keys (e.g., `ENG-1`, `ENG-2`) under high concurrency without race conditions.
- **Role-Based Access Control (RBAC):** Custom DRF permission classes enforcing granular access across `OWNER`, `ADMIN`, `MEMBER`, and `VIEWER` organization roles.
- **Query Optimization:** Eliminates N+1 query bottlenecks using `select_related` and composite database indexing on `(organization, project, status)`.
- **Field-Level Audit Logging:** Automatically tracks issue changes (`status`, `priority`, `assignee`, `title`) in JSON fields for full compliance history.
- **Interactive OpenAPI Documentation:** Auto-generated Swagger UI via `drf-spectacular`.

---

## Tech Stack

- **Backend:** Python 3.12, Django, Django REST Framework (DRF)
- **Database:** PostgreSQL 16 (Dockerized) / SQLite (Local fallback)
- **Authentication:** JWT (`djangorestframework-simplejwt`)
- **Containerization:** Docker & Docker Compose
- **API Docs:** OpenAPI 3.0 / Swagger UI (`drf-spectacular`)
- **Testing:** Django `APITestCase` & `APITransactionTestCase` (Isolation, RBAC & Concurrency suite)

---

## API Endpoints Overview

| Method | Endpoint | Description | Required Header |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register/` | Register a new user account | None |
| `POST` | `/api/auth/login/` | Obtain JWT access & refresh tokens | None |
| `POST` | `/api/tenants/organizations/` | Create a new organization (auto-assigns `OWNER`) | `Authorization` |
| `POST` | `/api/tenants/members/invite/` | Invite a user with a specific role (`ADMIN`/`MEMBER`/`VIEWER`) | `Authorization`, `X-Tenant-ID` |
| `GET/POST` | `/api/projects/` | List or create tenant-scoped projects | `Authorization`, `X-Tenant-ID` |
| `GET/POST` | `/api/issues/` | List, filter, or create concurrency-safe issues (`ENG-1`) | `Authorization`, `X-Tenant-ID` |
| `PATCH` | `/api/issues/{id}/` | Update issue status/assignee (triggers `ActivityLog`) | `Authorization`, `X-Tenant-ID` |

---

## Docker Setup (Recommended)

```bash
# 1. Clone the repository
git clone https://github.com
cd tenantflow-api

# 2. Start PostgreSQL 16 & Django API containers
docker compose up --build -d

# 3. Run automated security, RBAC & concurrency tests
docker compose exec web python manage.py test apps.projects
```

---

## Local Setup (Without Docker)

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

- **Swagger API Playground:** `http://localhost:8000/api/docs/`

---

## Sample API Requests

```bash
# 1. Login & Get JWT Token
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "alice@example.com", "password": "strongpassword"}'

# 2. Create an Organization (Tenant)
curl -X POST http://localhost:8000/api/tenants/organizations/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{"name": "Acme Corp", "slug": "acme-corp"}'

# 3. Create a Concurrency-Safe Issue (ENG-1)
curl -X POST http://localhost:8000/api/issues/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "X-Tenant-ID: <ORG_UUID>" \
  -d '{"project": "<PROJECT_UUID>", "title": "Fix login race condition", "priority": "HIGH"}'
```

---

## Screenshots

### Interactive OpenAPI / Swagger Documentation
![Swagger Endpoints](docs/swagger-endpoints.png)
![Swagger Endpoints 2](docs/swagger-endpoints1.png)
![OpenAPI Schemas](docs/swagger-schemas.png)

### Automated Security, RBAC & Concurrency Test Suite (PostgreSQL)
![Automated Tests](docs/test-results.png)
