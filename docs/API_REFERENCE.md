# Massar+ API Reference

Base URL: `https://api.massar.dz/api/v1`  
Auth: Bearer JWT (except public endpoints)

---

## 1. Authentication  `/auth`

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/auth/register` | ❌ | Create account (email + password) |
| POST | `/auth/login` | ❌ | Returns `access_token` + `refresh_token` |
| POST | `/auth/refresh` | ❌ | Refresh access token |
| POST | `/auth/logout` | ✅ | Invalidate refresh token |
| POST | `/auth/forgot-password` | ❌ | Send reset email |
| POST | `/auth/reset-password` | ❌ | Confirm reset with token |

### Register Request Body
```json
{
  "email": "student@example.com",
  "password": "min8chars",
  "full_name": "Mohamed Amine"
}
```

### Login Response
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "session_token": "uuid-for-onboarding-resume"
}
```

> **Note:** `session_token` is persisted in localStorage by the frontend for onboarding resumption.

---

## 2. Onboarding  `/onboarding`

Each step POSTs partial data. The backend upserts into the `onboarding_sessions` table using `session_token`. Steps are independent — the frontend can hit them in order or resume any step.

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/onboarding/session` | ✅ | Get current session state (resume support) |
| POST | `/onboarding/step/1` | ✅ | Save personal info |
| POST | `/onboarding/step/2` | ✅ | Save academic background |
| POST | `/onboarding/step/3` | ✅ | Save interests & goals |
| POST | `/onboarding/step/4` | ✅ | Save location & commute prefs |
| POST | `/onboarding/step/5` | ✅ | Save study habits & resources |
| GET | `/onboarding/session/status` | ✅ | Which steps are complete |

### GET `/onboarding/session` Response
```json
{
  "session_token": "uuid",
  "completed_steps": [1, 2],
  "last_step": 2,
  "data": {
    "personal": { ... },
    "academic": { ... }
  }
}
```

### POST `/onboarding/step/1` — Personal Info
```json
{
  "full_name": "string",
  "birth_year": 2004,
  "gender": "male | female | prefer_not_to_say",
  "wilaya_code": 16,
  "commune_name": "Bab El Oued",
  "email": "string",
  "phone": "string | null",
  "password": "string"
}
```

### POST `/onboarding/step/2` — Academic Background
```json
{
  "bac_stream": "sciences | lettres | math | technique | gestion | autre",
  "bac_year": 2023,
  "bac_average": 14.5,
  "bac_mention": "passable | assez_bien | bien | tres_bien",
  "strong_subjects": ["math", "physics"],
  "weak_subjects": ["history"],
  "currently_enrolled": true,
  "current_major": "string | null",
  "current_year": 2,
  "extracurriculars": ["robotics_club", "debate"]
}
```
> `current_major` and `current_year` **must be `null`** (not omitted) when `currently_enrolled` is false.

### POST `/onboarding/step/3` — Interests & Goals
```json
{
  "domains": ["technology", "medicine"],
  "liked_activities": ["building_things", "analyzing_data"],
  "work_style": ["team", "creative"],
  "environment_pref": "office | field | lab | remote | hospital | school | outdoor",
  "short_term_goal": "get_job | continue_masters | continue_phd | start_business | emigrate",
  "sector_preference": "public | private | both | ngo",
  "salary_priority": "low | medium | high",
  "extra_context": "string | null"
}
```

### POST `/onboarding/step/4` — Location & Commute
```json
{
  "home_wilaya": 16,
  "home_commune": "Kouba",
  "transport_modes": ["car", "bus"],
  "max_commute_min": 45,
  "has_personal_transport": true,
  "willing_to_relocate": "no | same_wilaya | nearby_wilaya | anywhere",
  "prefers_housing": false,
  "preferred_uni_type": "any | university | ecole | institute | grande_ecole",
  "preferred_language_of_study": "arabic | french | english | bilingual"
}
```

### POST `/onboarding/step/5` — Study Habits & Resources
```json
{
  "study_hours_per_day": 4,
  "learning_style": ["visual", "hands_on"],
  "resource_language": "arabic | french | english | mixed",
  "has_internet": true,
  "can_afford_paid": false,
  "biggest_concern": "string | null (max 300 chars)",
  "extra_notes": "string | null (max 500 chars)"
}
```

### Step Response (all steps)
```json
{
  "success": true,
  "step": 3,
  "next_step": 4,
  "session_token": "uuid"
}
```

---

## 3. AI Processing  `/ai`

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/ai/process` | ✅ | Trigger full AI pipeline after step 5 |
| GET | `/ai/result/{job_id}` | ✅ | Poll for results (or use WS) |
| POST | `/ai/refine` | ✅ | Re-run specific modules with delta |
| GET | `/ai/jobs` | ✅ | List all past jobs for a user |

### POST `/ai/process`
Triggered by the frontend immediately after step 5 completes.

**Request Body:** *(optional — backend already has the full session)*
```json
{
  "session_token": "uuid"
}
```

**Response (immediate — does NOT wait for AI):**
```json
{
  "job_id": "uuid",
  "status": "queued",
  "estimated_seconds": 30,
  "modules": ["major_suggestion", "travel_times", "internships", "resources", "study_plan"]
}
```

---

### GET `/ai/result/{job_id}`

Used by frontend polling (every 2–3s) or WebSocket subscription.

**Response:**
```json
{
  "job_id": "uuid",
  "status": "processing | partial | complete | failed",
  "modules": {
    "major_suggestion": {
      "status": "complete",
      "data": {
        "top_majors": [
          {
            "rank": 1,
            "name": "Génie Logiciel",
            "fit_score": 0.92,
            "reasoning": "Your math background and interest in technology...",
            "universities": ["USTHB", "ESI", "Polytechnique"]
          }
        ]
      }
    },
    "travel_times": {
      "status": "complete",
      "data": {
        "universities": [
          {
            "name": "USTHB",
            "wilaya": 16,
            "coordinates": { "lat": 36.71, "lng": 3.18 },
            "commute_by_mode": {
              "car": 22,
              "bus": 48,
              "walk": null
            },
            "within_limit": true
          }
        ]
      }
    },
    "internships": {
      "status": "processing",
      "data": null
    },
    "resources": {
      "status": "pending",
      "data": null
    },
    "study_plan": {
      "status": "pending",
      "data": null
    }
  }
}
```

---

### POST `/ai/refine`

Accepts only the changed fields + which modules to re-run. Does NOT re-run the full pipeline.

**Request Body:**
```json
{
  "job_id": "uuid",
  "delta": {
    "resource_language": "arabic",
    "max_commute_min": 60
  },
  "modules_to_rerun": ["resources", "travel_times"]
}
```

**Response (immediate):**
```json
{
  "job_id": "new-uuid",
  "parent_job_id": "original-uuid",
  "status": "queued",
  "modules_to_rerun": ["resources", "travel_times"]
}
```

---

## 4. Geography  `/geo`

Static data endpoints — these should be cached aggressively (CDN or Redis, TTL = 7 days).

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/geo/wilayas` | ❌ | All 58 wilayas |
| GET | `/geo/communes` | ❌ | All communes (filtered by wilaya) |
| GET | `/geo/universities` | ❌ | All universities with coordinates |

### GET `/geo/wilayas`
```json
[
  { "code": 16, "name_ar": "الجزائر", "name_fr": "Alger", "region": "centre" },
  { "code": 31, "name_ar": "وهران", "name_fr": "Oran", "region": "ouest" }
]
```

### GET `/geo/communes?wilaya=16`
```json
[
  { "code": "16001", "name": "Alger Centre", "wilaya_code": 16 },
  { "code": "16002", "name": "Sidi M'Hamed", "wilaya_code": 16 }
]
```

### GET `/geo/universities?wilaya=16&type=university`
```json
[
  {
    "id": "usthb",
    "name": "USTHB",
    "type": "university",
    "wilaya_code": 16,
    "commune": "Bab Ezzouar",
    "coordinates": { "lat": 36.7206, "lng": 3.1848 },
    "language_of_instruction": ["french", "arabic"],
    "available_majors": ["informatique", "mathematiques", "physique"]
  }
]
```

---

## 5. Users  `/users`

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/users/me` | ✅ | Get current user profile |
| PATCH | `/users/me` | ✅ | Update profile fields |
| DELETE | `/users/me` | ✅ | Delete account (GDPR) |
| GET | `/users/me/results` | ✅ | List all past AI result jobs |

---

## 6. WebSocket  `/ws`

| Path | Auth | Description |
|------|------|-------------|
| `ws://api.massar.dz/ws/ai/{job_id}` | Token via query param | Stream AI results in real-time |

### WS Message Format (server → client)
```json
{
  "event": "module_complete",
  "module": "major_suggestion",
  "data": { ... },
  "remaining_modules": ["internships", "resources", "study_plan"]
}
```

```json
{
  "event": "pipeline_complete",
  "job_id": "uuid"
}
```

---

## Error Format (all endpoints)

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "bac_average must be between 0 and 20",
    "field": "bac_average",
    "status": 422
  }
}
```

| Code | HTTP Status | Meaning |
|------|-------------|---------|
| `VALIDATION_ERROR` | 422 | Schema validation failed |
| `AUTH_REQUIRED` | 401 | Missing or invalid token |
| `FORBIDDEN` | 403 | Action not allowed |
| `NOT_FOUND` | 404 | Resource not found |
| `SESSION_EXPIRED` | 410 | Onboarding session too old |
| `JOB_NOT_FOUND` | 404 | AI job ID doesn't exist |
| `RATE_LIMITED` | 429 | Too many requests |
| `AI_FAILED` | 502 | Upstream AI service error |
