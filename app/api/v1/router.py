from fastapi import APIRouter

from app.api.v1.auth.router import router as auth_router
from app.api.v1.onboarding.router import router as onboarding_router
from app.api.v1.ai.router import router as ai_router
from app.api.v1.chat.router import router as chat_router
from app.api.v1.geo.router import router as geo_router
from app.api.v1.users.router import router as users_router
from app.api.v1.map.router import router as map_router

api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(onboarding_router)
api_router.include_router(ai_router)
api_router.include_router(chat_router)
api_router.include_router(geo_router)
api_router.include_router(users_router)
api_router.include_router(map_router)
