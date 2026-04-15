massar-backend/
├── app/
│   ├── __init__.py
│   ├── main.py                        # FastAPI app factory & startup
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py                    # Shared dependencies (DB session, auth, etc.)
│   │   │
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── router.py              # Aggregates all v1 routers
│   │   │   │
│   │   │   ├── auth/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── router.py          # /api/v1/auth/*
│   │   │   │   └── schemas.py
│   │   │   │
│   │   │   ├── onboarding/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── router.py          # /api/v1/onboarding/*
│   │   │   │   └── schemas.py
│   │   │   │
│   │   │   ├── ai/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── router.py          # /api/v1/ai/*
│   │   │   │   └── schemas.py
│   │   │   │
│   │   │   ├── geo/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── router.py          # /api/v1/geo/*
│   │   │   │   └── schemas.py
│   │   │   │
│   │   │   └── users/
│   │   │       ├── __init__.py
│   │   │       ├── router.py          # /api/v1/users/*
│   │   │       └── schemas.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py                  # Settings (env vars, secrets)
│   │   ├── security.py                # JWT, password hashing
│   │   ├── exceptions.py              # Custom HTTP exceptions
│   │   └── logging.py
│   │
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py                    # SQLAlchemy base
│   │   ├── session.py                 # Async DB engine & session factory
│   │   └── migrations/                # Alembic migrations
│   │       └── versions/
│   │
│   ├── models/                        # ORM models (SQLAlchemy)
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── onboarding_session.py
│   │   ├── ai_job.py
│   │   └── geo.py
│   │
│   ├── services/                      # Business logic layer
│   │   ├── __init__.py
│   │   ├── onboarding_service.py
│   │   ├── geo_service.py
│   │   ├── travel_service.py          # Routing API calls (Google Maps / ORS)
│   │   └── ai/
│   │       ├── __init__.py
│   │       ├── job_manager.py         # Dispatch & track parallel AI jobs
│   │       ├── major_module.py        # Major suggestion AI task
│   │       ├── travel_module.py       # Travel time AI task
│   │       ├── internship_module.py   # Internship search AI task
│   │       ├── resources_module.py    # Resource curation AI task
│   │       └── study_plan_module.py   # Study plan AI task
│   │
│   ├── workers/                       # Background job workers (Celery/ARQ)
│   │   ├── __init__.py
│   │   ├── celery_app.py              # Worker config
│   │   └── tasks.py                   # Task definitions
│   │
│   ├── websockets/
│   │   ├── __init__.py
│   │   └── result_stream.py           # WS endpoint for AI result streaming
│   │
│   └── utils/
│       ├── __init__.py
│       ├── geocoding.py               # Wilaya/commune → coordinates
│       └── validators.py              # Shared field validators
│
├── data/
│   ├── wilayas.json                   # 58 wilayas with codes & names
│   ├── communes.json                  # ~1541 communes keyed by wilaya code
│   └── universities.json             # Algerian universities with coordinates
│
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_onboarding.py
│   ├── test_ai.py
│   └── test_geo.py
│
├── .env.example
├── .env                               # gitignored
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml                     # Dependencies (Poetry or uv)
├── README.md
└── PROJECT_STRUCTURE.md              # This file
