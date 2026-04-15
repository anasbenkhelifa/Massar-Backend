# Massar+ — Frontend Integration Guide

> **For:** Flutter (App Team) and React (Web Team)  
> **Base URL (dev):** `http://localhost:8000/api/v1`  
> **Base URL (prod):** `https://api.massar.dz/api/v1`  
> **WebSocket (prod):** `wss://api.massar.dz/ws/ai/{job_id}?token=<access_token>`  
> **API Docs (dev only):** `http://localhost:8000/docs`

---

## Table of Contents

1. [Authentication Flow](#1-authentication-flow)
2. [Token Management](#2-token-management)
3. [Onboarding Flow (5 Steps)](#3-onboarding-flow)
4. [AI Processing & Results](#4-ai-processing--results)
5. [AI Chat (Conversational)](#5-ai-chat)
6. [Geography Endpoints](#6-geography-endpoints)
7. [User Profile](#7-user-profile)
8. [Error Handling](#8-error-handling)
9. [WebSocket Guide](#9-websocket)
10. [Flutter-Specific Notes](#10-flutter-specific-notes)
11. [React-Specific Notes](#11-react-specific-notes)
12. [Environment Setup](#12-environment-setup)

---

## 1. Authentication Flow

### Register a New User

```
POST /auth/register
Content-Type: application/json

{
  "email": "student@example.com",
  "password": "mypassword123",
  "full_name": "Mohamed Amine Benali",
  "phone": "+213555123456"   // optional
}
```

**Response 201:**
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "session_token": "uuid-for-onboarding"
}
```

> **Action:** Store `access_token`, `refresh_token`, and `session_token` immediately after register.

---

### Login

```
POST /auth/login
Content-Type: application/json

{
  "email": "student@example.com",
  "password": "mypassword123"
}
```

**Response 200:** Same shape as register response.

> **Action:** If `session_token` is present in response and `onboarding_complete` on the user is false, route to onboarding resume screen.

---

### Refresh Access Token

When you get a `401` response, attempt a token refresh before showing the login screen:

```
POST /auth/refresh
Content-Type: application/json

{
  "refresh_token": "<stored_refresh_token>"
}
```

**Response 200:** New `access_token` + `refresh_token`.

> **Action:** Replace stored tokens and retry the failed request.

---

### Logout

```
POST /auth/logout
Authorization: Bearer <access_token>
```

> **Action:** Delete all tokens from local storage/secure storage regardless of response.

---

## 2. Token Management

### Storage

| Platform | Storage |
|----------|---------|
| Flutter | `flutter_secure_storage` |
| React web | `localStorage` (access token), `httpOnly cookie` (refresh — ideal) or `localStorage` |

### What to Store

| Key | Value | Notes |
|-----|-------|-------|
| `massar_access_token` | JWT string | Short-lived (15 min) |
| `massar_refresh_token` | JWT string | 7 days |
| `massar_session_token` | UUID string | For onboarding resume |

### Request Headers

Every protected request must include:
```
Authorization: Bearer <access_token>
```

### Auto-Refresh Pattern

```
request → 401 → refresh → retry original request → success
                        ↘ 401 again → logout + redirect to login
```

---

## 3. Onboarding Flow

### Concept

- 5 steps, each POSTs independently
- Backend **saves immediately** — user can close app and resume
- On login, check `onboarding_complete` on the user. If false, call `GET /onboarding/session` to restore state
- `session_token` is required to identify the session — pass it in the request body OR it is inferred from the JWT

### Resume on App Open

```
GET /onboarding/session
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "session_token": "uuid",
  "completed_steps": [1, 2],
  "current_step": 3,
  "is_complete": false,
  "data": {
    "personal": { "full_name": "...", "wilaya_code": 16 },
    "academic": { "bac_stream": "sciences", ... }
  }
}
```

> **Action:** Navigate directly to the step after `current_step`. Pre-fill form fields from `data`.

---

### Step 1 — Personal Info

```
POST /onboarding/step/1
Authorization: Bearer <access_token>

{
  "full_name": "Mohamed Amine",
  "birth_year": 2004,
  "gender": "male",
  "wilaya_code": 16,
  "commune_name": "Bab Ezzouar",
  "email": "student@example.com",
  "phone": "+213555123456",
  "password": "mypassword123"
}
```

> **Note:** `gender` enum: `male | female | prefer_not_to_say`

---

### Step 2 — Academic Background

```
POST /onboarding/step/2
Authorization: Bearer <access_token>

{
  "bac_stream": "sciences",
  "bac_year": 2023,
  "bac_average": 14.75,
  "bac_mention": "bien",
  "strong_subjects": ["math", "physics"],
  "weak_subjects": ["history"],
  "currently_enrolled": true,
  "current_major": "Informatique",
  "current_year": 2,
  "extracurriculars": ["robotics_club"]
}
```

> **⚠️ Critical:** When `currently_enrolled` is `false`, you **must** send `"current_major": null` and `"current_year": null`. Do NOT omit these keys.

**Enums:**
- `bac_stream`: `sciences | lettres | math | technique | gestion | autre`
- `bac_mention`: `passable | assez_bien | bien | tres_bien`

---

### Step 3 — Interests & Goals

```
POST /onboarding/step/3
Authorization: Bearer <access_token>

{
  "domains": ["technology", "medicine"],
  "liked_activities": ["building_things", "analyzing_data"],
  "work_style": ["team", "analytical"],
  "environment_pref": "office",
  "short_term_goal": "continue_masters",
  "sector_preference": "private",
  "salary_priority": "high",
  "extra_context": "I want to work in AI"
}
```

**Enums:**
- `domains`: `technology | medicine | law | engineering | business | arts | education | science | agriculture | architecture | sport_science | journalism`
- `liked_activities`: `building_things | helping_people | writing | analyzing_data | designing | teaching | researching | organizing`
- `work_style` (multi): `solo | team | creative | analytical | hands_on | research | management`
- `environment_pref`: `office | field | lab | remote | hospital | school | outdoor`
- `short_term_goal`: `get_job | continue_masters | continue_phd | start_business | emigrate`
- `sector_preference`: `public | private | both | ngo`
- `salary_priority`: `low | medium | high`

---

### Step 4 — Location & Commute

```
POST /onboarding/step/4
Authorization: Bearer <access_token>

{
  "home_wilaya": 16,
  "home_commune": "Kouba",
  "transport_modes": ["car", "bus"],
  "max_commute_min": 45,
  "has_personal_transport": true,
  "willing_to_relocate": "nearby_wilaya",
  "prefers_housing": false,
  "preferred_uni_type": "any",
  "preferred_language_of_study": "french"
}
```

**Enums:**
- `transport_modes` (multi, **min 1**): `car | bus | train | taxi | walk | motorcycle`
- `max_commute_min`: integer, range 10–180 (use a slider)
- `willing_to_relocate`: `no | same_wilaya | nearby_wilaya | anywhere`
- `preferred_uni_type`: `any | university | ecole | institute | grande_ecole`
- `preferred_language_of_study`: `arabic | french | english | bilingual`

---

### Step 5 — Study Habits

```
POST /onboarding/step/5
Authorization: Bearer <access_token>

{
  "study_hours_per_day": 4,
  "learning_style": ["visual", "hands_on"],
  "resource_language": "french",
  "has_internet": true,
  "can_afford_paid": false,
  "biggest_concern": "I'm worried about finding a job",
  "extra_notes": "I also speak basic English"
}
```

> **Validation:** `study_hours_per_day` must be 1–12. Show a validation message for 0 — don't send it.  
> **Char counters:** `biggest_concern` max 300, `extra_notes` max 500.

**Enums:**
- `learning_style` (multi): `visual | auditory | reading | hands_on`
- `resource_language`: `arabic | french | english | mixed`

---

### Step Response (all steps)

```json
{
  "success": true,
  "step": 3,
  "next_step": 4,
  "session_token": "uuid",
  "completed_steps": [1, 2, 3]
}
```

> After step 5 response, immediately call `POST /ai/process`.

---

## 4. AI Processing & Results

### Trigger Pipeline

```
POST /ai/process
Authorization: Bearer <access_token>
Content-Type: application/json

{}
```

**Response 202 (immediate):**
```json
{
  "job_id": "uuid",
  "status": "queued",
  "estimated_seconds": 30,
  "modules": ["major_suggestion", "travel_times", "internships", "resources", "study_plan"]
}
```

> Store `job_id`. Start polling or open WebSocket immediately.

---

### Poll Results

```
GET /ai/result/{job_id}
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "job_id": "uuid",
  "status": "partial",
  "modules": {
    "major_suggestion": {
      "status": "complete",
      "data": {
        "top_majors": [
          {
            "rank": 1,
            "name": "Génie Logiciel",
            "fit_score": 0.92,
            "reasoning": "Your math background and interest in tech...",
            "suggested_universities": ["ESI", "USTHB"],
            "career_paths": ["Software Engineer"]
          }
        ]
      }
    },
    "travel_times": { "status": "complete", "data": { "universities": [...] } },
    "internships": { "status": "processing", "data": null },
    "resources": { "status": "pending", "data": null },
    "study_plan": { "status": "pending", "data": null }
  },
  "created_at": "2026-04-14T20:00:00Z",
  "completed_at": null
}
```

**Polling strategy:**
- Poll every **2–3 seconds**
- Render each module card as soon as `status === "complete"`
- Stop polling when top-level `status === "complete"` or `"failed"`
- Show a progress indicator based on count of completed modules

**Module status values:** `pending | processing | complete | failed`

---

### Refine Results

After the user changes something (e.g., "actually I prefer French resources"):

```
POST /ai/refine
Authorization: Bearer <access_token>

{
  "job_id": "original-uuid",
  "delta": {
    "resource_language": "arabic",
    "max_commute_min": 60
  },
  "modules_to_rerun": ["resources", "travel_times"]
}
```

**Response 202:**
```json
{
  "job_id": "new-uuid",
  "parent_job_id": "original-uuid",
  "status": "queued",
  "modules_to_rerun": ["resources", "travel_times"]
}
```

> Poll the new `job_id`. Only the specified modules will run.

**Delta → Module mapping** (use this to decide `modules_to_rerun`):

| Changed field | Modules to re-run |
|---------------|------------------|
| `resource_language`, `can_afford_paid`, `has_internet` | `resources` |
| `max_commute_min`, `transport_modes` | `travel_times` |
| `willing_to_relocate`, `preferred_uni_type` | `travel_times`, `major_suggestion` |
| `sector_preference` | `internships` |
| `short_term_goal` | `study_plan`, `major_suggestion` |
| `study_hours_per_day`, `learning_style` | `study_plan` |
| `domains`, `work_style` | `major_suggestion` |

---

## 5. AI Chat

The chat feature allows users to have ongoing conversations with the AI about their academic path, ask follow-up questions, get explanations, etc.

### Start or Continue a Conversation (non-streaming)

```
POST /chat/send
Authorization: Bearer <access_token>

{
  "message": "Explain what software engineering students study in year 1",
  "conversation_id": null   // null = new conversation, UUID = continue existing
}
```

**Response:**
```json
{
  "conversation_id": "uuid",
  "user_message": {
    "id": "uuid",
    "role": "user",
    "content": "Explain what software engineering students study in year 1",
    "created_at": "2026-04-14T20:00:00Z",
    "metadata": null
  },
  "assistant_message": {
    "id": "uuid",
    "role": "assistant",
    "content": "In the first year of software engineering...",
    "created_at": "2026-04-14T20:00:02Z",
    "metadata": null
  }
}
```

---

### Streaming Chat (recommended for chat UI)

```
POST /chat/stream
Authorization: Bearer <access_token>

{
  "message": "What universities in Oran offer computer science?",
  "conversation_id": "uuid-or-null"
}
```

**Response:** `Content-Type: text/event-stream`

```
data: {"chunk": "The "}
data: {"chunk": "main "}
data: {"chunk": "universities in Oran"}
data: {"chunk": " offering computer science are..."}
data: {"chunk": "", "done": true, "message_id": "uuid", "conversation_id": "uuid"}
```

**How to consume SSE:**

*Flutter:* Use `http` package with `StreamedResponse` and parse each line.  
*React:* Use the native `EventSource` API or `fetch` with `ReadableStream`.

---

### List Conversations

```
GET /chat/conversations
Authorization: Bearer <access_token>
```

Returns array of `{ id, title, created_at, updated_at }`.

---

### Get Message History

```
GET /chat/conversations/{conversation_id}/messages
Authorization: Bearer <access_token>
```

Returns array of messages ordered by `created_at` ascending.

---

### Delete a Conversation

```
DELETE /chat/conversations/{conversation_id}
Authorization: Bearer <access_token>
```

Returns `204 No Content`.

---

## 6. Geography Endpoints

These are **public** (no auth required) and should be aggressively cached by the client (24h+).

### All Wilayas

```
GET /geo/wilayas
```

```json
[
  {"code": 16, "name_ar": "الجزائر", "name_fr": "Alger", "region": "centre"},
  ...
]
```

### Communes for a Wilaya (cascading dropdown)

```
GET /geo/communes?wilaya=16
```

```json
[
  {"code": "16001", "name": "Alger Centre", "wilaya_code": 16},
  {"code": "16043", "name": "Bab Ezzouar", "wilaya_code": 16},
  ...
]
```

> **Implementation note:** When user selects a wilaya in the dropdown, immediately call this endpoint to populate the commune list. Cache results per wilaya code in-memory.

### Universities

```
GET /geo/universities
GET /geo/universities?wilaya=16
GET /geo/universities?wilaya=16&type=ecole
```

`type` values: `university | ecole | institute | grande_ecole`

---

## 7. User Profile

### Get Profile

```
GET /users/me
Authorization: Bearer <access_token>
```

```json
{
  "id": "uuid",
  "email": "student@example.com",
  "full_name": "Mohamed Amine",
  "phone": "+213555123456",
  "is_verified": false,
  "onboarding_complete": true,
  "created_at": "2026-04-14T20:00:00Z"
}
```

### Update Profile

```
PATCH /users/me
Authorization: Bearer <access_token>

{
  "full_name": "Mohamed Amine Benali",
  "phone": "+213555999888"
}
```

### Delete Account

```
DELETE /users/me
Authorization: Bearer <access_token>
```

Returns `204 No Content`. Client must delete all stored tokens.

### Past AI Results

```
GET /users/me/results
Authorization: Bearer <access_token>
```

Returns list of past AI jobs (for history/saved results screen).

---

## 8. Error Handling

All errors follow this consistent shape:

```json
{
  "detail": {
    "code": "VALIDATION_ERROR",
    "message": "bac_average must be between 0 and 20",
    "field": "bac_average",
    "status": 422
  }
}
```

### Error Codes

| Code | HTTP | When |
|------|------|------|
| `AUTH_REQUIRED` | 401 | Missing/invalid token |
| `TOKEN_EXPIRED` | 401 | JWT expired |
| `INVALID_CREDENTIALS` | 401 | Wrong email/password |
| `EMAIL_EXISTS` | 409 | Duplicate registration |
| `USER_NOT_FOUND` | 404 | User deleted/doesn't exist |
| `SESSION_NOT_FOUND` | 404 | No onboarding session |
| `SESSION_EXPIRED` | 410 | Session older than 30 days |
| `ONBOARDING_INCOMPLETE` | 400 | Tried to trigger AI without finishing steps |
| `JOB_NOT_FOUND` | 404 | Invalid job_id |
| `AI_FAILED` | 502 | AI pipeline error |
| `FORBIDDEN` | 403 | Trying to access another user's data |
| `RATE_LIMITED` | 429 | Too many requests |
| `VALIDATION_ERROR` | 422 | Schema validation failed |

### Handling Strategy

```
401 AUTH_REQUIRED → refresh token → retry → if still 401 → logout
401 TOKEN_EXPIRED  → same as above
409 EMAIL_EXISTS   → show "Email already in use" inline error
422 VALIDATION_ERROR → show field.message next to the corresponding input
429 RATE_LIMITED   → show "Please wait..." with exponential backoff
5xx               → show generic error toast, log to Sentry
```

---

## 9. WebSocket

For real-time AI result streaming (alternative to polling):

```
ws://localhost:8000/ws/ai/{job_id}?token=<access_token>
wss://api.massar.dz/ws/ai/{job_id}?token=<access_token>
```

> **Note:** Token is passed as a query param because WebSocket clients cannot set Authorization headers in browsers/Flutter.

### Event Types (server → client)

```json
// Module finished
{"event": "module_complete", "module": "major_suggestion", "data": {...}, "remaining_modules": ["travel_times", ...]}

// All done
{"event": "pipeline_complete", "job_id": "uuid"}

// Something went wrong
{"event": "pipeline_failed", "job_id": "uuid"}

// Auth error
{"event": "error", "message": "Job not found"}
```

### Close Codes

| Code | Meaning |
|------|---------|
| `4001` | Invalid token |
| `4004` | Job not found |
| `1000` | Normal closure (pipeline complete) |

---

## 10. Flutter-Specific Notes

### Packages to Use

```yaml
dependencies:
  http: ^1.2.0
  flutter_secure_storage: ^9.0.0
  web_socket_channel: ^3.0.0
```

### Token Interceptor (Dio alternative)

Use `http` with a custom `Client` that automatically adds the `Authorization` header and handles refresh:

```dart
class MassarHttpClient {
  final FlutterSecureStorage _storage = const FlutterSecureStorage();
  
  Future<http.Response> get(String path) async {
    final token = await _storage.read(key: 'massar_access_token');
    final response = await http.get(
      Uri.parse('$BASE_URL$path'),
      headers: {'Authorization': 'Bearer $token'},
    );
    if (response.statusCode == 401) {
      await _refreshToken();
      return get(path); // retry
    }
    return response;
  }
}
```

### SSE Streaming in Flutter

```dart
final request = http.Request('POST', Uri.parse('$BASE_URL/chat/stream'));
request.headers['Authorization'] = 'Bearer $token';
request.headers['Content-Type'] = 'application/json';
request.body = jsonEncode({'message': userMessage});

final streamedResponse = await http.Client().send(request);
streamedResponse.stream.transform(utf8.decoder).listen((chunk) {
  // Parse SSE: lines starting with "data: "
  if (chunk.startsWith('data: ')) {
    final json = jsonDecode(chunk.substring(6));
    if (json['done'] == true) {
      // complete
    } else {
      setState(() => _response += json['chunk']);
    }
  }
});
```

### Wilaya/Commune Cascading Dropdowns

```dart
// On wilaya selection:
final communes = await api.get('/geo/communes?wilaya=$selectedWilayaCode');
// Cache by wilaya code to avoid re-fetching
```

### WebSocket Connection

```dart
final channel = WebSocketChannel.connect(
  Uri.parse('wss://api.massar.dz/ws/ai/$jobId?token=$accessToken'),
);
channel.stream.listen((message) {
  final event = jsonDecode(message);
  if (event['event'] == 'module_complete') {
    // Update UI with event['data']
  }
});
```

---

## 11. React-Specific Notes

### Packages to Use

```bash
npm install axios @tanstack/react-query
```

### Axios Interceptor for Auto-Refresh

```typescript
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      const refresh = localStorage.getItem('massar_refresh_token');
      const { data } = await axios.post('/auth/refresh', { refresh_token: refresh });
      localStorage.setItem('massar_access_token', data.access_token);
      error.config.headers.Authorization = `Bearer ${data.access_token}`;
      return api.request(error.config);
    }
    return Promise.reject(error);
  }
);
```

### SSE Streaming in React

```typescript
const sendStreamMessage = async (message: string, conversationId?: string) => {
  const response = await fetch(`${BASE_URL}/chat/stream`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${getToken()}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ message, conversation_id: conversationId }),
  });

  const reader = response.body!.getReader();
  const decoder = new TextDecoder();

  let done = false;
  while (!done) {
    const { value, done: readerDone } = await reader.read();
    done = readerDone;
    const chunk = decoder.decode(value);
    const lines = chunk.split('\n').filter(l => l.startsWith('data: '));
    for (const line of lines) {
      const data = JSON.parse(line.slice(6));
      if (data.done) { /* complete */ }
      else setResponse(prev => prev + data.chunk);
    }
  }
};
```

### Polling AI Results with React Query

```typescript
const { data } = useQuery({
  queryKey: ['ai-result', jobId],
  queryFn: () => api.get(`/ai/result/${jobId}`).then(r => r.data),
  refetchInterval: (data) =>
    data?.status === 'complete' || data?.status === 'failed' ? false : 2500,
  enabled: !!jobId,
});
```

### Geo Cascading Dropdown

```typescript
const { data: communes } = useQuery({
  queryKey: ['communes', selectedWilaya],
  queryFn: () => api.get(`/geo/communes?wilaya=${selectedWilaya}`).then(r => r.data),
  enabled: !!selectedWilaya,
  staleTime: Infinity, // communes never change
});
```

---

## 12. Environment Setup

### Flutter `.env` or constants file

```dart
const String kApiBaseUrl = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://localhost:8000/api/v1',
);
const String kWsBaseUrl = String.fromEnvironment(
  'WS_BASE_URL',
  defaultValue: 'ws://localhost:8000',
);
```

### React `.env`

```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_WS_BASE_URL=ws://localhost:8000
```

---

## Health Check

```
GET http://localhost:8000/health

Response:
{
  "status": "ok",
  "version": "0.1.0",
  "environment": "development"
}
```

Use this to verify the backend is reachable before making API calls.

---

*Questions? Contact the backend team or open an issue in the repo.*  
*This document is auto-synced with the API implementation.*
