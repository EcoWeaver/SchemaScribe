from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, computed_field

ContentFormat = Literal["markdown", "plain", "json"]
SourceType = Literal["pdf", "text"]
Severity = Literal["WARNING", "ERROR"]


@dataclass(frozen=True)
class RawExtraction:
    """Extractors result. Raw, no checks."""

    text: str
    content_format: ContentFormat = "markdown"
    page_count: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class Issue(BaseModel):
    severity: Severity
    field_name: str
    code: str
    message: str


class Section(BaseModel):
    """Reserved for later.
    Could / should contain offset points into
    ExtractedDocument.content for reference."""

    title: str
    level: int = Field(ge=1)
    start_char: int = Field(ge=0)
    end_char: int = Field(ge=0)


class ExtractedDocument(BaseModel):
    source_path: Path  # unique key
    source_type: SourceType
    extractor: str  # e.g. "pymupdf"

    content: str  # full text, source of truth
    content_format: ContentFormat

    # Number of pages the library parsed.
    # None is reserved for inputs without page marking (e.g. .md or .txt files).
    # For a PDF, None means "library gave no number" and gets a warning.
    page_count: int | None = Field(default=None, ge=0)

    # Can be filled later if viable. Not touched currently.
    sections: list[Section] = Field(default_factory=list)

    # Unchanged library data. Nothing is lost.
    raw_metadata: dict[str, Any] = Field(default_factory=dict)

    # Filled by checks.run_checks() after the object is built.
    issues: list[Issue] = Field(default_factory=list)

    # Option for later (not implemented): file_hash (SHA-256 of the file).
    # It would allow caching of results and finding the same file twice.

    @computed_field  # type: ignore[prop-decorator]
    @property
    def file_name(self) -> str:
        return self.source_path.name

    # computed, so they can never differ from content
    @computed_field  # type: ignore[prop-decorator]
    @property
    def char_count(self) -> int:
        return len(self.content)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def word_count(self) -> int:
        return len(self.content.split())

    @property
    def has_errors(self) -> bool:
        return any(issue.severity == "ERROR" for issue in self.issues)
