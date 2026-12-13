from fastapi import APIRouter

from backend.app.api.auth import router as auth_router
from backend.app.api.exercises import router as exercises_router
from backend.app.api.sets import router as sets_router
from backend.app.api.users import router as users_router
from backend.app.api.workout_exercises import router as workout_exercises_router
from backend.app.api.workouts import router as workouts_router
from backend.app.api.trainer import router as trainer_router
from backend.app.api.workout_templates import router as workout_templates_router

main_router = APIRouter(prefix="/api")
main_router.include_router(auth_router)
main_router.include_router(users_router)
main_router.include_router(exercises_router)
main_router.include_router(workouts_router)
main_router.include_router(workout_exercises_router)
main_router.include_router(sets_router)
main_router.include_router(trainer_router)
main_router.include_router(workout_templates_router)