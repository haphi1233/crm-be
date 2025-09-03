from fastapi import APIRouter

from app.routers import auth, user, healthcheck
from app.api.routes import admin_routes, organization_routes

api_router = APIRouter(prefix="/api")

api_router.include_router(auth.router)
api_router.include_router(user.router)
api_router.include_router(admin_routes.router)
api_router.include_router(organization_routes.router)
api_router.include_router(healthcheck.router, tags=["Health-check"], prefix="/healthcheck")
