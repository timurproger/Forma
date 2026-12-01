from fastapi import APIRouter

from backend.app.api.auth import router as auth_router
from backend.app.api.exercises import router as exercises_router
from backend.app.api.users import router as users_router

main_router = APIRouter(prefix="/api/v1")
main_router.include_router(auth_router)
main_router.include_router(users_router)
main_router.include_router(exercises_router)
