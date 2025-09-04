import logging
import logging.config

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware

from app.common import Base
from app.core.database import engine
from app.core.config import settings
# Import models to register them with SQLAlchemy
from app.models import user_model, token_model
from app.models import company_model, department_model, employee_model
from app.models import asset_model, task_model
from app.core.rate_limiter import configure_rate_limits
from app.helpers.exception_handler import (
    APIException,
    exception_handler
)
from app.routers import api_router

logging.config.fileConfig(settings.LOGGING_CONFIG_FILE, disable_existing_loggers=False)
Base.metadata.create_all(bind=engine)

def get_application() -> FastAPI:
    application = FastAPI(
        title=settings.PROJECT_NAME, docs_url="/docs", redoc_url='/re-docs',
        openapi_url=f"{settings.API_PREFIX}/openapi.json",
      
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # Add rate limiting middleware
    rate_limiter = configure_rate_limits(application)
    application.add_middleware(type(rate_limiter))
    
    application.include_router(api_router.api_router, prefix=settings.API_PREFIX)
    application.add_exception_handler(APIException, exception_handler)
    
    # Mount static files for avatars
    application.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

    return application


app = get_application()
if __name__ == '__main__':
    uvicorn.run(app, host="0.0.0.0", port=8000)
