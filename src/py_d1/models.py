from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator

from .types import (
    ExportStatus,
    ImportStatus,
    Jurisdiction,
    LocationHint,
    ReplicationMode,
    ServedByRegion,
)


class CloudflareError(BaseModel):
    code: int
    message: str
    documentation_url: str | None = None
    source: dict[str, str] | None = None


class CloudflareResponse(BaseModel):
    success: bool
    errors: list[CloudflareError] = Field(default_factory=list)
    messages: list[CloudflareError] = Field(default_factory=list)


class ResultInfo(BaseModel):
    count: int | None = None
    page: int | None = None
    per_page: int | None = None
    total_count: int | None = None


class QueryTimings(BaseModel):
    sql_duration_ms: float | None = None


class QueryMeta(BaseModel):
    changed_db: bool | None = None
    changes: int | None = None
    duration: float | None = None
    last_row_id: int | None = None
    rows_read: int | None = None
    rows_written: int | None = None
    served_by_colo: str | None = None
    served_by_primary: bool | None = None
    served_by_region: ServedByRegion | None = None
    size_after: int | None = None
    timings: QueryTimings | None = None


class ReadReplication(BaseModel):
    mode: ReplicationMode


class CreateDatabaseRequest(BaseModel):
    name: str
    jurisdiction: Jurisdiction | None = None
    primary_location_hint: LocationHint | None = None


class UpdateDatabaseRequest(BaseModel):
    read_replication: ReadReplication | None = None


class DatabaseInfo(BaseModel):
    uuid: str | None = None
    name: str | None = None
    created_at: str | None = None
    version: str | None = None
    jurisdiction: Jurisdiction | None = None
    file_size: int | None = None
    num_tables: int | None = None
    read_replication: ReadReplication | None = None

    @field_validator("created_at", mode="before")
    @classmethod
    def normalize_created_at(cls, v: Any) -> str | None:
        if v is None:
            return None
        if isinstance(v, datetime):
            return v.isoformat()
        return str(v)


class ListDatabasesResponse(CloudflareResponse):
    result: list[DatabaseInfo] = Field(default_factory=list)
    result_info: ResultInfo | None = None


class GetDatabaseResponse(CloudflareResponse):
    result: DatabaseInfo | None = None


class CreateDatabaseResponse(CloudflareResponse):
    result: DatabaseInfo | None = None


class UpdateDatabaseResponse(CloudflareResponse):
    result: DatabaseInfo | None = None


class DeleteDatabaseResponse(CloudflareResponse):
    result: dict[str, Any] | None = None


class SingleQueryRequest(BaseModel):
    sql: str
    params: list[str] | None = None


class BatchQueryItem(BaseModel):
    sql: str
    params: list[str] | None = None


class BatchQueryRequest(BaseModel):
    batch: list[BatchQueryItem]


class QueryResultItem(BaseModel):
    meta: QueryMeta | None = None
    results: list[dict[str, Any]] | None = None
    success: bool | None = None


class QueryResponse(CloudflareResponse):
    result: list[QueryResultItem] = Field(default_factory=list)


class RawResultData(BaseModel):
    columns: list[str] | None = None
    rows: list[list[Any]] | None = None


class RawResultItem(BaseModel):
    meta: QueryMeta | None = None
    results: RawResultData | None = None
    success: bool | None = None


class RawQueryResponse(CloudflareResponse):
    result: list[RawResultItem] = Field(default_factory=list)


class ExportDumpOptions(BaseModel):
    no_data: bool | None = None
    no_schema: bool | None = None
    tables: list[str] | None = None


class ExportRequest(BaseModel):
    output_format: str = "polling"
    current_bookmark: str | None = None
    dump_options: ExportDumpOptions | None = None


class ExportResultPayload(BaseModel):
    filename: str | None = None
    signed_url: str | None = None


class ExportResult(BaseModel):
    at_bookmark: str | None = None
    error: str | None = None
    messages: list[str] = Field(default_factory=list)
    result: ExportResultPayload | None = None
    status: ExportStatus | None = None
    success: bool | None = None
    type: str | None = None


class ExportResponse(CloudflareResponse):
    result: ExportResult | None = None


class ImportInitRequest(BaseModel):
    action: str = "init"
    etag: str


class ImportIngestRequest(BaseModel):
    action: str = "ingest"
    etag: str
    filename: str


class ImportPollRequest(BaseModel):
    action: str = "poll"
    current_bookmark: str


class ImportResultMeta(BaseModel):
    changed_db: bool | None = None
    changes: int | None = None
    duration: float | None = None
    last_row_id: int | None = None
    rows_read: int | None = None
    rows_written: int | None = None
    served_by_colo: str | None = None
    served_by_primary: bool | None = None
    served_by_region: ServedByRegion | None = None
    size_after: int | None = None
    timings: QueryTimings | None = None


class ImportResultPayload(BaseModel):
    final_bookmark: str | None = None
    meta: ImportResultMeta | None = None
    num_queries: int | None = None


class ImportResult(BaseModel):
    at_bookmark: str | None = None
    error: str | None = None
    filename: str | None = None
    messages: list[str] = Field(default_factory=list)
    result: ImportResultPayload | None = None
    status: ImportStatus | None = None
    success: bool | None = None
    type: str | None = None
    upload_url: str | None = None


class ImportResponse(CloudflareResponse):
    result: ImportResult | None = None


class TimeTravelRestoreRequest(BaseModel):
    bookmark: str | None = None
    timestamp: str | None = None


class TimeTravelRestoreResponse(CloudflareResponse):
    result: dict[str, Any] | None = None
