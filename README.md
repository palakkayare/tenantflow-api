# Multi-Tenant Project Management API (Jira / Linear Clone)

A production-grade, multi-tenant SaaS backend built with **Django** and **Django REST Framework (DRF)**. Designed for strict tenant data isolation, concurrency-safe issue tracking, role-based access control (RBAC), and automated audit trails.

## Key Engineering Highlights

- **Strict Multi-Tenancy & Data Isolation:** Uses a shared-database, shared-schema architecture powered by Python `contextvars`, custom `TenantMiddleware` (`X-Tenant-ID`), and a custom `TenantManager` to automatically scope every ORM query to the active organization.
- **Concurrency-Safe Sequential Ticket Keys:** Implements database transactions (`transaction.atomic()`) and row-level locking (`select_for_update()`) to safely generate sequential project issue keys (e.g., `ENG-1`, `ENG-2`) under concurrent load without race conditions.
- **Role-Based Access Control (RBAC):** Custom DRF permission classes enforcing granular access across `OWNER`, `ADMIN`, `MEMBER`, and `VIEWER` organization roles.
- **Query Optimization:** Eliminates N+1 query bottlenecks using `select_related` and composite database indexing on `(organization, project, status)`.
- **Audit Logging & OpenAPI Docs:** Tracks field-level issue history (`status`, `priority`, `assignee`) in JSON fields and provides interactive Swagger documentation via `drf-spectacular`.

## Tech Stack
- **Backend:** Python, Django, Django REST Framework (DRF)
- **Authentication:** JWT (`djangorestframework-simplejwt`)
- **Documentation:** OpenAPI 3.0 / Swagger (`drf-spectacular`)
- **Testing:** Django `APITestCase` (Cross-tenant security & isolation suite)

## Quick Start

```bash
# 1. Clone & activate virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run migrations & start server
python manage.py migrate
python manage.py runserver
```

- **Interactive Swagger UI:** `http://localhost:8000/api/docs/`
- **Run Security & Isolation Tests:** `python manage.py test apps.projects`
