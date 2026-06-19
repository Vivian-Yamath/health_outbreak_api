# Health Outbreak Monitoring System — API

Django REST Framework backend that serves the three dashboard roles:
**Admin** (national), **CMO** (region-scoped, submits reports), and
**Health Officer** (region-scoped, read-only).

## Setup

```bash
cd api
pip install -r requirements.txt
python manage.py migrate
python manage.py seed          # demo regions, diseases, users, reports, outbreaks, alerts
python manage.py runserver 127.0.0.1:8000
```

The Next.js frontend reads `NEXT_PUBLIC_API_BASE_URL` (see
`health-outbreak/.env.local`, default `http://127.0.0.1:8000/api`).

## Demo accounts (password: `password123`)

| Email | Role | Region |
|-------|------|--------|
| admin@health.go.tz | Admin | National |
| cmo.dar@health.go.tz | CMO | Dar es Salaam |
| officer.mwanza@health.go.tz | Health Officer | Mwanza |
| officer.dodoma@health.go.tz | Health Officer | Dodoma |

## Endpoints (prefix `/api`)

| Method | Path | Access |
|--------|------|--------|
| POST | `/auth/login/` | public — returns `{access, refresh, user}` |
| POST | `/auth/refresh/` | public |
| GET | `/auth/me/` | authenticated |
| GET | `/dashboard/stats/` | role-aware aggregations |
| GET | `/dashboard/case-trend/` | region-scoped time series |
| GET | `/dashboard/cases-by-region/` | region-scoped totals |
| GET/POST | `/reports/` | read: all; create: Admin/CMO (region auto-set) |
| PATCH | `/reports/{id}/status/` | Admin approve/reject |
| GET | `/outbreaks/` | region-scoped (write: Admin) |
| GET/PATCH | `/notifications/` | national + own region; `/{id}/read/` |
| GET/POST | `/users/` | Admin only |
| GET | `/regions/`, `/diseases/`, `/districts/?region=` | lookups |

## Role scoping

Non-admin users only ever see data for their own region — enforced in every
queryset (`get_queryset`) and in the dashboard aggregations, not just the UI.
