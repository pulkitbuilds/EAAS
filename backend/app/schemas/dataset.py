from datetime import datetime
from typing import Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class TestCaseCreate(BaseModel):
    split: str = "test"
    input_payload: dict[str, Any]
    expected_output: dict[str, Any] | None = None
    ground_truth: str | None = None
    context_documents: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)


class DatasetCreate(BaseModel):
    project_id: UUID
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    test_cases: list[TestCaseCreate] = Field(default_factory=list)


class DatasetVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    dataset_id: UUID
    version_number: int
    content_hash: str
    row_count: int
    split_stats: dict
    created_at: datetime


class DatasetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    name: str
    description: str | None
    tags: list[str]
    created_at: datetime
    latest_version: DatasetVersionResponse | None = None
