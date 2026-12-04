# Healthcare Backend (Django + DRF + PostgreSQL + JWT)

## Setup
```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env        # then edit SECRET_KEY and DB credentials
# create the database once:
psql -U postgres -c "CREATE DATABASE healthcare_db;"

python manage.py makemigrations accounts patients doctors mappings
python manage.py migrate
python manage.py runserver
```

## Run tests
Tests need a database user with permission to create a test DB (default Postgres `postgres` user works):
```bash
python manage.py test
```

## Project layout
```
config/     settings (env-driven), root urls, custom exception handler
accounts/   register + login (JWT) + token refresh
patients/   Patient model/CRUD (scoped to the creating user)
doctors/    Doctor model/CRUD (readable by all, editable by creator)
mappings/   Patient<->Doctor assignments
```

## Endpoints
All endpoints except register/login need `Authorization: Bearer <access token>`.

| Method | URL | Description |
|---|---|---|
| POST | /api/auth/register/ | `{name, email, password}` |
| POST | /api/auth/login/ | `{email, password}` -> `access`, `refresh` |
| POST | /api/auth/token/refresh/ | `{refresh}` -> new `access` |
| POST/GET | /api/patients/ | create / list own patients |
| GET/PUT/PATCH/DELETE | /api/patients/<id>/ | own patient detail |
| POST/GET | /api/doctors/ | create / list all doctors |
| GET/PUT/PATCH/DELETE | /api/doctors/<id>/ | read: anyone; write: creator only |
| POST/GET | /api/mappings/ | assign doctor to patient / list mappings |
| GET | /api/mappings/<patient_id>/ | doctors assigned to a patient |
| DELETE | /api/mappings/<id>/ | remove a mapping |

## Quick curl walkthrough
```bash
curl -X POST localhost:8000/api/auth/register/ -H "Content-Type: application/json" \
  -d '{"name":"Asha","email":"asha@example.com","password":"StrongPass#2026"}'

TOKEN=$(curl -s -X POST localhost:8000/api/auth/login/ -H "Content-Type: application/json" \
  -d '{"email":"asha@example.com","password":"StrongPass#2026"}' | python -c "import sys,json;print(json.load(sys.stdin)['access'])")

curl -X POST localhost:8000/api/patients/ -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"Ravi","age":42,"gender":"M","phone":"+91 98765 43210"}'

curl -X POST localhost:8000/api/doctors/ -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"Meera Rao","email":"meera@example.com","specialization":"Cardiology","experience_years":12}'

curl -X POST localhost:8000/api/mappings/ -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"patient":1,"doctor":1}'
```

## Design notes
- **Auth**: Django's built-in `User` (email stored as username, name in `first_name`); passwords are hashed and checked with Django's validators.
- **Data isolation**: patients and mappings are filtered by the logged-in user, so other users' records return 404.
- **Doctors** are a shared directory (anyone authenticated can list/read), but only the creator can edit/delete.
- **`/api/mappings/<n>/`** is `GET` = patient id, `DELETE` = mapping id, as the spec defines both on the same URL shape.
- **`GET /api/mappings/`** returns mappings for the caller's own patients (not other users' patient data).
- **Errors** use one shape: `{"status_code": 400, "errors": {...}}`.
- Secrets/DB credentials come from environment variables (`.env`, git-ignored).
