from pydantic import BaseModel, ConfigDict


class PaginationMeta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    page: int
    limit: int
    total_items: int
    total_pages: int
    has_next: bool
    has_previous: bool


class PaginatedResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list
    meta: PaginationMeta
