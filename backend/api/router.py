from fastapi import APIRouter

try:
    from backend.api.evaluation import router as eval_router
    from backend.api.health import router as health_router
    from backend.api.rag import router as rag_router
    from backend.api.workflow import router as workflow_router
except ImportError:
    from api.evaluation import router as eval_router
    from api.health import router as health_router
    from api.rag import router as rag_router
    from api.workflow import router as workflow_router

api_router = APIRouter()

# Include all modular routers
api_router.include_router(health_router)
api_router.include_router(rag_router)
api_router.include_router(workflow_router)
api_router.include_router(eval_router)

__all__ = ["api_router"]
