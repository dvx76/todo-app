from fastapi import APIRouter

from backend.dependencies import TodoServiceDep

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("", summary="List all tags currently in use")
def list_tags(service: TodoServiceDep) -> list[str]:
    """Sorted alphabetically, without duplicates."""
    return service.list_tags()
