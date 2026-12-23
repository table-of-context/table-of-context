from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Query,
    Response,
    status,
)

from app.activity import service
from app.activity.model import TableOfContextActivity
from app.activity.schemas import (
    TableOfContextActivityFeedResponse,
    TableOfContextActivityResponse,
    TableOfContextActivityWrite,
    TableOfContextFeedEventType,
    TableOfContextRecentActivityResponse,
)
from app.core.dependencies import DatabaseSession, get_current_user
from app.users.model import User

router = APIRouter()


@router.post(
    "/table-of-context-activities",
    response_model=TableOfContextActivityResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_table_of_context_activity(
    data: TableOfContextActivityWrite,
    db: DatabaseSession,
    current_user: Annotated[User, Depends(get_current_user)],
) -> TableOfContextActivity:
    return service.create_table_of_context_activity(data, db, current_user)


@router.get(
    "/table-of-context-activities", response_model=list[TableOfContextActivityResponse]
)
def list_table_of_context_activities(
    db: DatabaseSession,
    current_user: Annotated[User, Depends(get_current_user)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
) -> list[TableOfContextActivity]:
    return service.list_table_of_context_activities(db, current_user, offset, limit)


@router.get(
    "/table-of-context-activities/recent",
    response_model=list[TableOfContextRecentActivityResponse],
)
def list_recent_table_of_context_activities(
    db: DatabaseSession,
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[TableOfContextRecentActivityResponse]:
    return service.list_recent_table_of_context_activities(db, current_user)


@router.get(
    "/table-of-context-activities/feed",
    response_model=TableOfContextActivityFeedResponse,
)
def list_table_of_context_activity_feed(
    db: DatabaseSession,
    current_user: Annotated[User, Depends(get_current_user)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    days: Annotated[
        int | None,
        Query(ge=0, le=365, description="Use 0 to include activity from all time."),
    ] = 30,
    event_type: TableOfContextFeedEventType | None = None,
    search: Annotated[str, Query(max_length=200)] = "",
) -> TableOfContextActivityFeedResponse:
    return service.list_table_of_context_activity_feed(
        db,
        current_user,
        offset=offset,
        limit=limit,
        days=days,
        event_type=event_type,
        search=search,
    )


@router.get(
    "/table-of-context-activities/{activity_id}",
    response_model=TableOfContextActivityResponse,
)
def read_table_of_context_activity(
    activity_id: int,
    db: DatabaseSession,
    current_user: Annotated[User, Depends(get_current_user)],
) -> TableOfContextActivity:
    return service.read_table_of_context_activity(activity_id, db, current_user)


@router.put(
    "/table-of-context-activities/{activity_id}",
    response_model=TableOfContextActivityResponse,
)
def update_table_of_context_activity(
    activity_id: int,
    data: TableOfContextActivityWrite,
    db: DatabaseSession,
    current_user: Annotated[User, Depends(get_current_user)],
) -> TableOfContextActivity:
    return service.update_table_of_context_activity(activity_id, data, db, current_user)


@router.delete(
    "/table-of-context-activities/{activity_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_table_of_context_activity(
    activity_id: int,
    db: DatabaseSession,
    current_user: Annotated[User, Depends(get_current_user)],
) -> Response:
    service.delete_table_of_context_activity(activity_id, db, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
