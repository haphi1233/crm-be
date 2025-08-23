from fastapi import APIRouter

from app.routers import auth, user, healthcheck

router = APIRouter()

router.include_router(healthcheck.router, tags=["Health-check"], prefix="/healthcheck")
router.include_router(auth.router, tags=["Authentication"], prefix="/auth")
router.include_router(user.router, tags=["User"], prefix="/users")
