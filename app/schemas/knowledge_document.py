from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class KnowledgeDocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)
    source_name: str | None = Field(default=None, max_length=255)
    source_type: str = Field(default="text", min_length=1, max_length=50)


class KnowledgeDocumentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=1)
    source_name: str | None = Field(default=None, max_length=255)
    source_type: str | None = Field(default=None, min_length=1, max_length=50)

    @model_validator(mode="after")
    def validate_update_fields(self):
        if not self.model_fields_set:
            raise ValueError("至少提供一个需要修改的字段")

        for field_name in self.model_fields_set:
            value = getattr(self, field_name)
            if isinstance(value, str) and not value.strip():
                raise ValueError(f"{field_name} 不能为空")

        return self


class KnowledgeDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    source_name: str | None
    source_type: str
    status: str
    is_deleted: bool
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class KnowledgeIndexResponse(BaseModel):
    document_id: int
    chunk_count: int
    status: str


class KnowledgePublishResponse(BaseModel):
    document_id: int
    status: str
    message: str


class KnowledgeDeleteResponse(BaseModel):
    document_id: int
    is_deleted: bool
    message: str