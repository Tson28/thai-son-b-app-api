from pydantic import BaseModel, ConfigDict, field_validator


class LabelCreateRequest(BaseModel):
    name: str
    color: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Label name is required")
        return value.strip()


class LabelUpdateRequest(BaseModel):
    name: str | None = None
    color: str | None = None


class LabelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    name: str
    color: str | None = None
