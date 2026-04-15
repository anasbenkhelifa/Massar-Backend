# 🎓 Massar+ Backend

**A sophisticated AI-powered educational guidance platform for Algerian students**

[![Python](https://img.shields.io/badge/Python-3.12+-blue?style=flat-square&logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-green?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Latest-336791?style=flat-square&logo=postgresql)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/Redis-7.4+-DC382D?style=flat-square&logo=redis)](https://redis.io/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker)](https://www.docker.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)

> **Massar+ is your personal AI-powered educational compass**, guiding Algerian students through academic choices, career planning, and educational resources with precision and intelligence.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [Project Architecture](#project-architecture)
- [Quick Start](#quick-start)
- [Development](#development)
- [API Endpoints](#api-endpoints)
- [Environment Configuration](#environment-configuration)
- [Database](#database)
- [Workers & Background Jobs](#workers--background-jobs)
- [WebSocket Streaming](#websocket-streaming)
- [Deployment](#deployment)
- [Contributing](#contributing)
- [License](#license)

---

## 🌟 Overview

**Massar+** is a backend service that empowers Algerian students with intelligent guidance through:

- 🤖 **AI-Driven Recommendations**: Personalized major suggestions based on academic profile
- 🗺️ **Geospatial Intelligence**: Campus location analysis and travel time optimization
- 📚 **Resource Curation**: Curated learning materials and internship opportunities
- 💬 **Conversational AI**: Chat-based guidance and Q&A support
- 🔄 **Session Persistence**: Multi-step onboarding with resume capability
- ⚡ **Real-time Streaming**: WebSocket support for AI response streaming
- 🚀 **Scalable Architecture**: Async-first design with Celery workers for background tasks

The platform integrates with:
- **Google Generative AI** for intelligent recommendations
- **Google Maps API** for travel time and distance calculations
- **PostgreSQL** for persistent data
- **Redis** for caching and job queuing

---

## 🎯 Key Features

### 1. **Authentication & Authorization**
- Secure JWT-based authentication
- Email/password registration and login
- Refresh token mechanism for session management
- Password reset flow with email verification

### 2. **Intelligent Onboarding**
- Multi-step enrollment process with resume capability
- Personal information collection
- Academic background assessment
- Interest and preference profiling
- Resume-aware sessions for interrupted flows

### 3. **AI-Powered Recommendations**
- **Major Suggestions**: Algorithm-driven major recommendations based on student profile
- **Travel Analysis**: Campus accessibility analysis with travel time calculations
- **Internship Matching**: Curated internship opportunities aligned with major
- **Resource Recommendations**: Personalized study materials and references
- **Study Planning**: Customized academic roadmaps

### 4. **Geographic Intelligence**
- Wilaya and commune-based location mapping
- University directory with real coordinates
- Travel time optimization between locations
- Campus accessibility analysis

### 5. **Real-time Communication**
- WebSocket-based AI response streaming
- Background job tracking and status updates
- Server-sent events for long-running operations

---

## 🛠️ Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Web Framework** | FastAPI 0.135+ | Async REST API & WebSocket support |
| **Database** | PostgreSQL | Persistent data storage with JSONB support |
| **Async ORM** | SQLAlchemy 2.0+ | Type-safe database queries |
| **Cache/Queue** | Redis 7.4+ | Session caching and job queue |
| **Task Queue** | Celery 5.6+ | Background job processing |
| **AI Integration** | Google Generative AI | Intelligent recommendations |
| **Authentication** | Python-Jose + Passlib | JWT tokens and password hashing |
| **Validation** | Pydantic 2.13+ | Runtime data validation |
| **HTTP Client** | HTTPX | Async HTTP requests |
| **Server** | Uvicorn 0.44+ | ASGI application server |
| **Container** | Docker & Docker Compose | Development and production environments |
| **Proxy** | Nginx | Reverse proxy and load balancing |

---

## 📐 Project Architecture

```
massar-backend/
├── app/                          # Main application package
│   ├── main.py                  # FastAPI app factory & startup
│   ├── api/                     # API layer
│   │   ├── deps.py             # Dependency injection (DB, auth, etc.)
│   │   └── v1/                 # API v1 endpoints
│   │       ├── auth/           # Authentication routes
│   │       ├── onboarding/     # Onboarding steps
│   │       ├── ai/             # AI recommendation routes
│   │       ├── users/          # User management
│   │       ├── chat/           # Chat routes
│   │       ├── geo/            # Geographic data
│   │       └── map/            # Map & location routes
│   ├── core/                    # Core configuration & utilities
│   │   ├── config.py           # Environment settings
│   │   ├── security.py         # JWT & password utilities
│   │   └── exceptions.py       # Custom exceptions
│   ├── db/                      # Database layer
│   │   ├── base.py             # SQLAlchemy declarative base
│   │   ├── session.py          # Async engine & session factory
│   │   └── migrations/         # Alembic database migrations
│   ├── models/                 # SQLAlchemy ORM models
│   │   ├── user.py             # User model
│   │   ├── ai_job.py           # AI job tracking
│   │   ├── chat.py             # Chat messages
│   │   └── onboarding_session.py  # Onboarding progress
│   ├── services/               # Business logic layer
│   │   ├── map_service.py      # Map & location services
│   │   ├── travel_service.py   # Travel time calculations
│   │   └── ai/
│   │       ├── chat_service.py # Chat/conversation logic
│   │       └── modules.py      # AI recommendation modules
│   ├── workers/                # Background tasks (Celery)
│   │   ├── celery_app.py       # Worker configuration
│   │   └── tasks.py            # Task definitions
│   └── websockets/             # WebSocket handlers
│       └── result_stream.py    # AI result streaming
├── data/                        # Static data files
│   ├── wilayas.json           # 58 Algerian wilayas
│   ├── communes.json          # ~1541 communes
│   ├── universities.json      # University directory
│   └── companies.json         # Company database
├── docs/                        # Documentation
│   ├── API_REFERENCE.md       # Comprehensive API docs
│   ├── MAP_FEATURE.md         # Map feature guide
│   ├── FRONTEND_INTEGRATION.md # Frontend integration guide
│   └── MASSAR_PLUS_OVERVIEW.md # Product overview
├── docker-compose.yml         # Docker services orchestration
├── Dockerfile                 # Container image definition
├── pyproject.toml            # Project dependencies & metadata
└── main.py                   # Application entry point
```

---

## 🚀 Quick Start

### Prerequisites

- **Python**: 3.12 or higher
- **Docker & Docker Compose**: Latest versions
- **Git**: For version control
- **API Keys** (optional for full features):
  - Google Generative AI API key
  - Google Maps API key

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/massar-backend.git
cd massar-backend
```

2. **Create environment file**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start services with Docker Compose**
```bash
docker-compose up -d
```

This launches:
- **FastAPI Backend**: `http://localhost:8000`
- **PostgreSQL**: Port 5432
- **Redis**: Port 6379
- **Nginx Reverse Proxy**: `http://localhost:80`

4. **Verify the setup**
```bash
curl http://localhost:8000/docs  # Interactive API docs
```

---

## 💻 Development

### Local Setup (without Docker)

1. **Install dependencies with `uv`**
```bash
uv sync
```

2. **Activate virtual environment**
```bash
# On Windows
.venv\Scripts\Activate.ps1
# On macOS/Linux
source .venv/bin/activate
```

3. **Configure environment**
```bash
cp .env.example .env
# Edit .env with local settings
```

4. **Run database migrations**
```bash
alembic upgrade head
```

5. **Start the development server**
```bash
python main.py
# Or for auto-reload:
uvicorn app.main:app --reload --port 8000
```

6. **Start Celery worker** (in a separate terminal)
```bash
celery -A app.workers.celery_app worker --loglevel=info
```

### Available Scripts

Located in `scripts/`:
- `setup_dev.sh` - Development environment setup
- `setup_prod.sh` - Production environment setup
- `scrape_cpst.py` - Scrape CPST resources data
- `commands.sh` - Common CLI commands

---

## 📡 API Endpoints

### Base URL
```
http://localhost:8000/api/v1
```

### Authentication
```
POST   /auth/register              # Register new user
POST   /auth/login                 # Login & get tokens
POST   /auth/refresh               # Refresh access token
POST   /auth/logout                # Logout
POST   /auth/forgot-password       # Request password reset
POST   /auth/reset-password        # Confirm password reset
```

### Onboarding
```
GET    /onboarding/session         # Get current session state
POST   /onboarding/step/1          # Save personal info
POST   /onboarding/step/2          # Save academic background
POST   /onboarding/step/3          # Save preferences
POST   /onboarding/submit          # Complete onboarding
```

### AI Recommendations
```
POST   /ai/analyze                 # Trigger AI analysis
GET    /ai/jobs/{job_id}           # Get job status
WS     /ai/stream/{job_id}         # Stream AI results
```

### Users
```
GET    /users/me                   # Get current user profile
PUT    /users/me                   # Update user profile
GET    /users/{user_id}            # Get user details (admin)
```

### Chat
```
POST   /chat/messages              # Send chat message
GET    /chat/history               # Get chat history
WS     /chat/stream                # Real-time chat streaming
```

### Geographic Data
```
GET    /geo/wilayas                # List all wilayas
GET    /geo/wilayas/{id}/communes  # Get communes in wilaya
GET    /geo/universities           # List universities
GET    /geo/search                 # Geocode location
```

### Map
```
POST   /map/directions             # Get directions (travel time)
POST   /map/distance               # Calculate distance
GET    /map/nearby                 # Find nearby locations
```

**Full API documentation**: See [API_REFERENCE.md](docs/API_REFERENCE.md)

---

## 🔧 Environment Configuration

Create a `.env` file in the project root:

```env
# Application
APP_HOST=0.0.0.0
APP_PORT=8000
DEBUG=false
SECRET_KEY=your-super-secret-key-change-in-production

# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost/massar_db
DATABASE_ECHO=false

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
JWT_REFRESH_EXPIRATION_DAYS=7

# Email
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SENDER_EMAIL=noreply@massar.dz

# AI & External APIs
GOOGLE_GENAI_API_KEY=your-google-genai-api-key
GOOGLE_MAPS_API_KEY=your-google-maps-api-key

# Celery
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# CORS
ALLOWED_ORIGINS=http://localhost:3000,https://massar.dz
```

---

## 🗄️ Database

### Architecture
- **Type**: PostgreSQL 14+
- **ORM**: SQLAlchemy 2.0 (async)
- **Migrations**: Alembic

### Core Models

**User**
```python
- id (UUID, primary key)
- email (unique)
- full_name
- password_hash
- is_verified
- is_active
- created_at
- updated_at
```

**OnboardingSession**
```python
- id (UUID, primary key)
- user_id (foreign key)
- session_token (for resume support)
- step_completed (1-5)
- personal_info (JSONB)
- academic_info (JSONB)
- preferences (JSONB)
- created_at
- completed_at
```

**AIJob**
```python
- id (UUID, primary key)
- user_id (foreign key)
- job_type (major_suggestion, travel_analysis, etc.)
- status (pending, processing, completed, failed)
- input_data (JSONB)
- result (JSONB)
- error_message
- created_at
- updated_at
```

**Chat**
```python
- id (UUID, primary key)
- user_id (foreign key)
- ai_job_id (foreign key, optional)
- message_type (user, assistant)
- content
- created_at
```

### Running Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback last migration
alembic downgrade -1
```

---

## ⚙️ Workers & Background Jobs

### Celery Configuration

Background tasks are processed by Celery workers using Redis as the message broker.

**Task Types:**
- `process_ai_analysis` - Run AI recommendations
- `generate_study_plan` - Create personalized study roadmap
- `send_email` - Email notifications
- `cache_geocoding` - Pre-cache location data

### Running Workers

```bash
# Development
celery -A app.workers.celery_app worker --loglevel=info

# Production (with concurrency)
celery -A app.workers.celery_app worker --loglevel=info --concurrency=4 --pool=prefork
```

### Monitoring Tasks

```bash
# Start Flower (Celery monitoring)
celery -A app.workers.celery_app flower
# Access at: http://localhost:5555
```

---

## 📡 WebSocket Streaming

### Real-time AI Results Streaming

**Endpoint**: `ws://localhost:8000/api/v1/ai/stream/{job_id}`

**Features:**
- Real-time streaming of AI-generated content
- Automatic connection management
- Graceful error handling
- Reconnection support

**Example (JavaScript):**
```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/ai/stream/job-123');

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('AI Response:', data.content);
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};
```

---

## 🐳 Deployment

### Docker Compose (Development & Production)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f app

# Stop all services
docker-compose down

# Rebuild images
docker-compose build --no-cache
```

### Services in docker-compose.yml

- **FastAPI App**: Main application service
- **PostgreSQL**: Database server
- **Redis**: Cache and message broker
- **Celery Worker**: Background task processor
- **Nginx**: Reverse proxy

### Production Deployment

See [setup_prod.sh](scripts/setup_prod.sh) for production-ready deployment configuration.

Key considerations:
- SSL/TLS certificates (Let's Encrypt)
- Health checks and auto-recovery
- Log aggregation
- Monitoring and alerting

---

## 📚 Documentation

- **[API Reference](docs/API_REFERENCE.md)** - Complete endpoint documentation
- **[Frontend Integration Guide](docs/FRONTEND_INTEGRATION.md)** - Integration instructions
- **[Map Feature Guide](docs/MAP_FEATURE.md)** - Map and location features
- **[Massar+ Overview](docs/MASSAR_PLUS_OVERVIEW.md)** - Product features
- **[CPST Frontend Guide](docs/CPST_FRONTEND_GUIDE.md)** - CPST integration

---

## 🤝 Contributing

We welcome contributions! Please follow these steps:

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'Add amazing feature'`)
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. **Open** a Pull Request

### Code Standards

- Follow PEP 8 style guide
- Use type hints for all functions
- Write docstrings for modules and classes
- Include unit tests for new features
- Run `black` for code formatting

```bash
# Format code
black app/

# Type checking
mypy app/

# Linting
ruff check app/
```

---

## 📄 License

This project is licensed under the **MIT License** - see [LICENSE](LICENSE) file for details.

---

## 📞 Support

- 📧 **Email**: support@massar.dz
- 🐛 **Issues**: [GitHub Issues](https://github.com/yourusername/massar-backend/issues)
- 💬 **Discussions**: [GitHub Discussions](https://github.com/yourusername/massar-backend/discussions)

---

<div align="center">

**Made with ❤️ for Algerian Students**

[![Stars](https://img.shields.io/github/stars/yourusername/massar-backend?style=social)](https://github.com/yourusername/massar-backend)
[![Forks](https://img.shields.io/github/forks/yourusername/massar-backend?style=social)](https://github.com/yourusername/massar-backend)

</div>
