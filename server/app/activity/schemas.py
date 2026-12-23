from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TableOfContextActivityEventType = Literal["view", "open", "favorite", "search_click"]
TableOfContextFeedEventType = Literal[
    TableOfContextActivityEventType, "update", "delete"
]
TableOfContextActivityEntityType = Literal[
    "data_product", "business_term", "domain", "glossary", "use_case"
]


class TableOfContextActivityWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: int = Field(gt=0)
    entity_type: TableOfContextActivityEntityType
    entity_id: int = Field(gt=0)
    event_type: Literal["view"] = "view"


class TableOfContextActivityResponse(TableOfContextActivityWrite):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int
    event_type: TableOfContextActivityEventType = Field()
    timestamp: datetime


class TableOfContextRecentActivityResponse(TableOfContextActivityResponse):
    entity_name: str | None
    glossary_id: int | None


class TableOfContextActivitySummary(BaseModel):
    views: int
    opens: int
    favorites: int
    search_clicks: int


class TableOfContextActivityFeedItem(BaseModel):
    """A personal interaction or a minimal catalogue change receipt."""

    id: int
    user_id: int
    entity_type: TableOfContextActivityEntityType
    entity_id: int
    event_type: TableOfContextFeedEventType
    timestamp: datetime
    entity_name: str | None
    glossary_id: int | None


class TableOfContextActivityFeedResponse(BaseModel):
    items: list[TableOfContextActivityFeedItem]
    total: int
    summary: TableOfContextActivitySummary
