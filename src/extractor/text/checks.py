from collections.abc import Callable
from functools import partial

from extractor.text.model import ExtractedDocument, Issue

DEFAULT_MIN_PAGES = 3

Check = Callable[[ExtractedDocument], list[Issue]]


def check_page_count(
    doc: ExtractedDocument, min_pages: int = DEFAULT_MIN_PAGES
) -> list[Issue]:
    # plain text files have no(ne) pages, lets collectively cry about it
    if doc.source_type != "pdf":
        return []

    pages = doc.page_count
    if pages is None:
        return [
            Issue(
                severity="WARNING",
                field_name="page_count",
                code="page_count_missing",
                message="The extractor gave no page count.",
            )
        ]
    if pages == 0:
        return [
            Issue(
                severity="ERROR",
                field_name="page_count",
                code="page_count_zero",
                message="No pages were parsed.",
            )
        ]
    if pages < min_pages:
        return [
            Issue(
                severity="WARNING",
                field_name="page_count",
                code="page_count_low",
                message=f"Only {pages} page(s) found (minimum expected: {min_pages}). "
                "The file can be cut or incomplete.",
            )
        ]
    return []


def run_checks(
    doc: ExtractedDocument, min_pages: int = DEFAULT_MIN_PAGES
) -> list[Issue]:
    # to check another field: write another function and add it here
    checks: list[Check] = [
        partial(check_page_count, min_pages=min_pages),
    ]
    issues: list[Issue] = []
    for check in checks:
        issues.extend(check(doc))
    return issues
