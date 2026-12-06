from uuid import UUID, uuid4

from sqlalchemy import ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, JSONBType, StringArrayType, TenantMixin, TimestampMixin


class Dataset(Base, TenantMixin, TimestampMixin):
    __tablename__ = "datasets"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[list[str]] = mapped_column(StringArrayType, default=list, nullable=False)

    versions: Mapped[list["DatasetVersion"]] = relationship(back_populates="dataset")


class DatasetVersion(Base, TenantMixin, TimestampMixin):
    __tablename__ = "dataset_versions"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    dataset_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("datasets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    s3_uri: Mapped[str | None] = mapped_column(String(512), nullable=True)
    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    split_stats: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)

    dataset: Mapped["Dataset"] = relationship(back_populates="versions")
    test_cases: Mapped[list["TestCase"]] = relationship(back_populates="dataset_version")


class TestCase(Base, TenantMixin, TimestampMixin):
    __tablename__ = "test_cases"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    dataset_version_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("dataset_versions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    split: Mapped[str] = mapped_column(String(32), default="test", nullable=False)
    input_payload: Mapped[dict] = mapped_column(JSONBType, nullable=False)
    expected_output: Mapped[dict | None] = mapped_column(JSONBType, nullable=True)
    ground_truth: Mapped[str | None] = mapped_column(Text, nullable=True)
    context_documents: Mapped[list[str]] = mapped_column(StringArrayType, default=list, nullable=False)
    meta: Mapped[dict] = mapped_column("metadata", JSONBType, default=dict, nullable=False)
    tags: Mapped[list[str]] = mapped_column(StringArrayType, default=list, nullable=False)

    dataset_version: Mapped["DatasetVersion"] = relationship(back_populates="test_cases")
