# Massar+ — Project Overview & Roadmap

> **Massar** (مسار) — Arabic for "path" or "trajectory."  
> An AI-powered academic guidance platform for Algerian students making post-Bac decisions.

---

## 1. What Is Massar+?

Massar+ is a conversational onboarding application that collects a student's academic, personal, and logistical profile across five lightweight steps, then runs a multi-module AI pipeline to produce:

- **Top 3 major recommendations** with fit scores and reasoning
- **Ranked university list** with real commute times per transport mode
- **Nearby internship opportunities** relevant to the suggested field
- **Curated learning resources** (books, MOOCs, YouTube channels) filtered by language and budget
- **Semester-by-semester study plan** with weekly milestones

The product is **not a form** — it is designed to feel like a conversation. Every screen should feel lightweight, friendly, and fast.

---

## 2. The User Journey

```
Register / Login
      ↓
Step 1: Personal Info       (name, DOB, wilaya, commune, email)
      ↓
Step 2: Academic Background (Bac stream, grades, enrollment status)
      ↓
Step 3: Interests & Goals   (domains, work style, short-term goal)
      ↓
Step 4: Location & Commute  (transport, max commute, relocation willingness)
      ↓
Step 5: Study Habits        (hours/day, learning style, resource access)
      ↓
POST /ai/process  →  job_id returned immediately
      ↓
Results screen  (modules appear one by one as they finish)
      ↓
Refine loop  (user tweaks one parameter → only affected modules re-run)
```

---

## 3. Stack Decisions

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| Framework | **FastAPI** (Python) | Async-first, OpenAPI auto-docs, excellent for AI/ML integration |
| Database | **PostgreSQL** | Relational, JSONB for flexible profile storage |
| ORM | **SQLAlchemy 2.x** (async) | Type-safe, async sessions |
| Migrations | **Alembic** | Version-controlled schema changes |
| Auth | **JWT** (access + refresh) | Stateless, mobile-friendly |
| Job Queue | **Celery + Redis** | Reliable async task execution; easy to parallelize the 5 AI modules |
| Caching | **Redis** | Geo data, session state, job status |
| WebSockets | **FastAPI native WS** | Real-time streaming of AI results |
| AI/LLM | **Gemini / OpenAI** (TBD) | Major suggestion, study plan, resources |
| Routing API | **OpenRouteService** (free) | Travel time calculation; Google Maps as paid fallback |
| Geocoding | **Nominatim / Google Geocoding** | Convert commune names to lat/lng |
| Containerization | **Docker + docker-compose** | Single-command local dev and deployment |

---

## 4. Three Core Architectural Decisions

### 4.1 Partial State Persistence

Every POST to `/onboarding/step/{n}` performs an **upsert** — it saves that step's data to the database immediately, regardless of whether other steps are complete. This means:

- A student can close the app mid-flow and return days later.
- The frontend stores only a `session_token` in localStorage.
- On app open, if a `session_token` exists, call `GET /onboarding/session` to restore progress.
- Sessions expire after **30 days** of inactivity.

### 4.2 Asynchronous Parallel AI Processing

After step 5, the frontend POSTs to `/ai/process`. The backend:

1. Returns a `job_id` immediately (< 200ms response time).
2. Dispatches **5 independent Celery tasks** in parallel, one per module.
3. Each task writes its result to Redis and PostgreSQL as it completes.
4. The frontend polls `GET /ai/result/{job_id}` every 2–3 seconds OR subscribes to a WebSocket for push-based streaming.

**Module speed order (estimated fastest to slowest):**

| Module | Est. Time | Reason |
|--------|-----------|--------|
| Major suggestion | 8–12s | LLM call, small context |
| Travel times | 5–15s | Routing API, multiple universities |
| Resources | 10–15s | LLM + filtering |
| Internships | 15–30s | External scraping or DB query |
| Study plan | 20–40s | Longest LLM generation |

The frontend renders each card **as its module completes** — users never see a blank loading screen.

### 4.3 The Refine Loop

After seeing results, users will want to adjust one parameter. The `/ai/refine` endpoint accepts:
- A **delta object** — only the changed fields
- A **list of modules to re-run** — backend does not touch the others

This keeps refinement fast and cheap. The frontend should derive which modules are affected from the changed field (e.g., changing `resource_language` → re-run `resources` only; changing `max_commute_min` → re-run `travel_times` only).

**Delta → Module mapping:**
```
resource_language       → resources
can_afford_paid         → resources
max_commute_min         → travel_times
transport_modes         → travel_times
willing_to_relocate     → travel_times, major_suggestion
sector_preference       → internships
short_term_goal         → study_plan, major_suggestion
study_hours_per_day     → study_plan
```

---

## 5. Data Model Overview

### `users`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| email | VARCHAR UNIQUE | |
| password_hash | VARCHAR | bcrypt |
| full_name | VARCHAR | |
| created_at | TIMESTAMP | |
| is_active | BOOLEAN | |

### `onboarding_sessions`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| user_id | UUID FK | → users |
| session_token | UUID UNIQUE | Stored client-side |
| step_1_data | JSONB | personal info |
| step_2_data | JSONB | academic |
| step_3_data | JSONB | interests |
| step_4_data | JSONB | location |
| step_5_data | JSONB | study habits |
| completed_steps | INT[] | e.g. [1, 2, 3] |
| last_updated | TIMESTAMP | |
| expires_at | TIMESTAMP | 30 days |

### `ai_jobs`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | job_id |
| user_id | UUID FK | |
| session_id | UUID FK | |
| parent_job_id | UUID NULL | for refined jobs |
| status | ENUM | queued/processing/partial/complete/failed |
| created_at | TIMESTAMP | |
| completed_at | TIMESTAMP NULL | |

### `ai_job_results`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| job_id | UUID FK | |
| module | VARCHAR | e.g. "major_suggestion" |
| status | ENUM | pending/processing/complete/failed |
| result | JSONB | module output |
| completed_at | TIMESTAMP NULL | |

---

## 6. Geo Data Strategy

Algeria has **58 wilayas** and **~1541 communes**. The frontend must never hardcode these.

**Backend provides:**
- `GET /geo/wilayas` → static JSON, cache 7 days
- `GET /geo/communes?wilaya={code}` → static JSON per wilaya, cache 7 days
- `GET /geo/universities` → with coordinates and available majors

**Geo data pipeline:**
1. Load `data/wilayas.json` and `data/communes.json` from seed files on first deploy.
2. Geocode each university using Nominatim (offline batch job) → store coordinates in DB.
3. At AI job time, geocode the student's commune → cache result in Redis.

**For travel time calculation:**
- Student coordinates + university coordinates → OpenRouteService API
- Calculate for each `transport_mode` the student selected
- Filter universities that exceed `max_commute_min` before ranking

---

## 7. External Integrations

| Service | Purpose | API | Free Tier |
|---------|---------|-----|-----------|
| OpenRouteService | Travel time + routing | REST | ✅ 2000 req/day |
| Nominatim (OSM) | Geocoding communes | REST | ✅ (rate limited) |
| Google Maps Directions | Fallback routing | REST | 💰 $5/1000 req |
| Google Geocoding | Fallback geocoding | REST | 💰 $5/1000 req |
| Gemini / GPT-4 | LLM for AI modules | REST | 💰 per token |
| Emploitic / Anapec | Internship data | Scraping or partnership | TBD |

---

## 8. Frontend Contract (Key Agreements)

These must be agreed upon before any code is written on either side:

1. **`currently_enrolled = false`** → send `"current_major": null, "current_year": null` — NOT omit the keys.
2. **Wilaya/commune is always integers/strings** — the frontend sends `wilaya_code: 16`, never `"Alger"`.
3. **`session_token` lives in localStorage** — passed as part of all onboarding requests or derived from JWT.
4. **Polling interval for AI results** = 2–3 seconds; stop polling when `status === "complete"`.
5. **WebSocket token auth** = pass JWT as query param `?token=...` (headers not supported in most WS clients).
6. **`transport_modes` minimum** = at least one must be selected before step 4 is valid.
7. **`study_hours_per_day`** = range 1–12, rejection of 0 with a UX message, not a 422 error.
8. **`biggest_concern` max** = 300 chars → show character counter on frontend.
9. **`extra_notes` max** = 500 chars → show character counter.
10. **Refine delta** → frontend is responsible for building the delta and the `modules_to_rerun` list based on what changed.

---

## 9. Immediate Next Steps (Phase 1)

- [ ] Set up project with FastAPI + Poetry/uv
- [ ] Configure PostgreSQL + Alembic migrations
- [ ] Configure Redis
- [ ] Docker Compose for local dev (postgres, redis, app, worker)
- [ ] Implement auth endpoints (register, login, refresh)
- [ ] Implement onboarding step endpoints (1–5 with upsert logic)
- [ ] Seed geo data (wilayas, communes JSON files)
- [ ] Implement `/geo/*` endpoints
- [ ] Set up Celery worker skeleton
- [ ] Implement `/ai/process` (dispatch 5 tasks)
- [ ] Implement polling via `GET /ai/result/{job_id}`
- [ ] Implement WebSocket result streaming
- [ ] Implement first AI module (major suggestion)
- [ ] Add OpenRouteService integration for travel times
- [ ] Implement refine endpoint

---

## 10. Future Phases

### Phase 2 — AI Quality
- Fine-tune prompts per module with Algerian academic context
- Add a feedback mechanism (thumbs up/down per major suggestion)
- Use feedback to improve scoring over time

### Phase 3 — Live Data
- Integrate live Bac results announcements (if API exists)
- Partner with Emploitic or Anapec for real internship data
- Add ENSEIGNEMENTSUP.DZ university data scraping

### Phase 4 — Scale
- Horizontal scaling of Celery workers
- CDN for geo data (CloudFlare R2)
- Rate limiting per user tier (free vs. premium)
- Admin dashboard for monitoring job queues and user analytics

### Phase 5 — Premium Features
- Save & compare multiple career paths
- Share results via link
- Multi-language UI (Arabic RTL, French, English)
- Collaboration: students share profile with a mentor/parent for review

---

## 11. Security Checklist

- [ ] Passwords hashed with bcrypt (never stored in plain text)
- [ ] JWTs are short-lived (15min access, 7-day refresh)
- [ ] All endpoints behind HTTPS
- [ ] Rate limiting: 10 req/min on auth, 60 req/min otherwise
- [ ] CORS configured to only allow the frontend domain
- [ ] Input validation on all fields (Pydantic schemas)
- [ ] AI job results scoped to the authenticated user only
- [ ] GDPR-style `DELETE /users/me` wipes all PII and results

---

*Document maintained by the Massar+ backend team.*  
*Last updated: April 2026*
