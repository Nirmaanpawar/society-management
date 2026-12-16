# Society Management Platform

A multi-tenant backend REST API for managing cooperative housing societies, buildings, apartment units, ownership transfers, physical assets, maintenance tickets, billing charges, payment allocations, society meetings, resolutions, and legal share certificates.

Built with **Python 3.12**, **Django 6.1**, **Django REST Framework**, **SimpleJWT**, **drf-spectacular (OpenAPI / Swagger UI)**, **PostgreSQL 16**, and **Docker Compose**.

---

## Key Architectural Highlights

* **Multi-Tenant Identity vs. Role Separation:**
  * User credentials and global oversight live on [`accounts.User`](backend/accounts/models.py) (`is_platform_admin`).
  * Society memberships live on [`user_society_roles.UserSocietyRole`](backend/user_society_roles/models.py), allowing one user to hold different time-bound roles (`start_date` / `end_date`) across multiple societies simultaneously (e.g., Facility Manager in Society A and Member in Society B).
* **Two-Tier Multi-Tenant Data Isolation:**
  * **Queryset-level isolation:** List endpoints scope database queries via `society_ids_for(request.user)` so tenants never see records from other societies.
  * **Object-level authorization:** Detail endpoints enforce custom DRF permission classes ([`accounts/permissions.py`](backend/accounts/permissions.py)) resolving every object's parent society.
* **Normalized PostgreSQL Schema (3NF) & Constraints:**
  * Referential integrity protected by `on_delete=models.PROTECT` on societies, buildings, units, ownerships, payments, and meetings.
  * Engine-level `UniqueConstraint` and `CheckConstraint` rules (composite building/unit/certificate uniqueness, partial unique active primary owner per unit, percentage sum $\le 100\%$, date-range bounds, billing month day-1 normalization, and non-empty transaction reference uniqueness).
* **Domain Workflows & Security:**
  * **Maintenance:** Residents report issues in their society (status/assignee tampering stripped in serializer); technicians update only assigned tickets; facility managers oversee assignment.
  * **Financial Ledger:** Separates `MaintenanceCharge`, `Payment`, and `PaymentAllocation`, preventing over-allocation across payments or charges and blocking failed/cancelled allocations.
  * **Share Certificates:** Validates PDF uploads via size limit ($\le 50\text{ KB}$), `.pdf` extension, and raw `%PDF` magic-byte header inspection, with streaming downloads and non-destructive cancellation.

---

## Role Matrix

| Role | Buildings / Units / Assets | Maintenance | Billing & Allocations | Meetings & Resolutions | Share Certificates |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Platform Admin** | Full CRUD (all societies) | Full CRUD (all) | Full CRUD (all) | Full CRUD (all) | Full CRUD (all) |
| **Facility Manager** | Full CRUD (own society) | Assign & manage | Full CRUD (own society) | Full CRUD (own society) | Issue, cancel, download |
| **Chairman / Secretary** | Read-only (own society) | Report own issues | Full CRUD (own society) | Full CRUD (own society) | Read (if manager role) |
| **Treasurer** | Read-only (own society) | Report own issues | Full CRUD (own society) | Read-only (own society) | — |
| **Technician** | Read-only (own society) | View & `PATCH` assigned | Read-only (own units) | Read-only (own society) | — |
| **Member** | Read-only (own society) | Report & view own | Read-only (own units) | Read-only (own society) | — |

---

## API Endpoints Overview

Interactive documentation is available once running:
* **Swagger UI:** `/api/docs/`
* **ReDoc:** `/api/redoc/`
* **OpenAPI Schema:** `/api/schema/`

| Module | Endpoints |
| :--- | :--- |
| **Authentication** | `POST /api/token/`, `POST /api/token/refresh/`, `GET /api/accounts/me/` |
| **Societies & Roles** | `/api/societies/`, `/api/user-society-roles/` |
| **Properties** | `/api/buildings/`, `/api/units/` |
| **Owners & Ownership** | `/api/owners/`, `/api/ownerships/` |
| **Assets & Maintenance** | `/api/assets/`, `/api/maintenance/` |
| **Billing & Payments** | `/api/maintenance-charges/`, `/api/payments/`, `/api/payment-allocations/` |
| **Governance** | `/api/meetings/`, `/api/resolutions/` |
| **Share Certificates** | `/api/share-certificates/`, `/api/share-certificates/<id>/cancel/`, `/api/share-certificates/<id>/download/` |

All list endpoints support optional pagination via `?page=<n>&page_size=<m>`.

---

## Quickstart (Docker Compose)

1. **Configure environment variables:**
   ```bash
   cd backend
   cp .env.example .env
   ```
   Update `SECRET_KEY` and `DB_PASSWORD` in `backend/.env` with strong local credentials.

2. **Start PostgreSQL and Django containers:**
   ```bash
   docker compose up -d --build
   ```

3. **Apply database migrations:**
   ```bash
   docker exec building_assets_web python manage.py migrate
   ```

4. **Seed optional demo data (2 societies, 5 personas, buildings, assets, tickets, billing):**
   ```bash
   docker exec building_assets_web python manage.py seed_demo_data
   ```
   Default demo accounts created (`DemoPass@123` unless overridden via `--password`):
   * `anil_admin` (Platform Admin)
   * `vikram` (`FACILITY_MANAGER` in Green Valley Society, `MEMBER` in Lake View Society)
   * `rahul` (`TECHNICIAN` in Green Valley Society)
   * `priya` (`MEMBER` & flat owner in Green Valley Society)
   * `anita` (`FACILITY_MANAGER` in Lake View Society)

5. **Explore the API:**
   Open `http://localhost:8000/api/docs/` in your browser, call `POST /api/token/` to obtain an `access` JWT, click **Authorize**, and enter `Bearer <access_token>`.

---

## Running Automated Tests

Run the full automated test suite inside Docker against PostgreSQL 16:

```bash
docker exec building_assets_web python manage.py test
```

Run schema and migration consistency checks:

```bash
docker exec building_assets_web python manage.py check
docker exec building_assets_web python manage.py makemigrations --check --dry-run
docker exec building_assets_web python manage.py spectacular --validate --file /tmp/schema.yaml
```
