from dataclasses import dataclass, field
from pathlib import Path

from cli.config import PdfConfig
from errors import UserError
from extractor.text.checks import run_checks
from extractor.text.loader import load_extractor
from extractor.text.model import ExtractedDocument, RawExtraction


@dataclass
class ExtractionReport:
    documents: list[ExtractedDocument] = field(default_factory=list)
    failures: list[tuple[Path, Exception]] = field(default_factory=list)

    @property
    def usable_documents(self) -> list[ExtractedDocument]:
        # a document with an ERROR stays in the report but is not passed on
        return [doc for doc in self.documents if not doc.has_errors]


def build_document(
    path: Path, raw: RawExtraction, extractor_name: str
) -> ExtractedDocument:
    return ExtractedDocument(
        source_path=path,
        source_type="pdf",
        extractor=extractor_name,
        content=raw.text,
        content_format=raw.content_format,
        page_count=raw.page_count,
        raw_metadata=raw.metadata,
    )


def extract_pdfs(config: PdfConfig) -> ExtractionReport:
    # iterate over all files to collect all files from directories
    pdf_files = resolve_paths(config.pdf_paths, config.recursive)

    # load library
    extractor = load_extractor(config.extractor)
    print(
        f"\nStarting extraction of {len(pdf_files)} PDF(s) with {config.extractor}  ..."
    )

    report = ExtractionReport()
    for file_path in pdf_files:
        try:
            raw = extractor.extract(file_path)
            doc = build_document(file_path, raw, config.extractor)
            doc.issues = run_checks(doc)
        except UserError:
            # e.g. library not installed: stop with a clear message
            raise
        except Exception as e:
            report.failures.append((file_path, e))
            print(f"  - Warning: failed to process <{file_path.name}> ")
            continue

        report.documents.append(doc)
        print(
            f"  - Converted <{doc.file_name}>: "
            f"{doc.page_count} page(s), {doc.word_count} words"
        )
        for issue in doc.issues:
            print(f"      [{issue.severity}] {issue.field_name}: {issue.message}")
        if doc.has_errors:
            print("      -> This file is skipped.")

    if report.failures:
        print(f"\nFailed to convert {len(report.failures)} file(s)!")
        for path, error in report.failures:
            print(f"  - {path.name}: {error}")

    if not report.usable_documents:
        raise UserError("No file could be extracted without errors.")

    return report


def resolve_paths(raw_paths: list[Path], search_recursive: bool):
    # use set to eliminate duplicates when searching directories
    file_paths = set()
    invalid_paths = set()
    glob_pattern = "**/*.pdf" if search_recursive else "*.pdf"

    # collect pdf files from directory paths
    for path in raw_paths:
        if path.is_dir():
            for file in path.glob(glob_pattern):
                if file.is_file():
                    file_paths.add(file.resolve())
        else:
            # if file type is different from pdf, dont process it
            if path.suffix.lower() == ".pdf":
                file_paths.add(path.resolve())
            else:
                invalid_paths.add(path.resolve())

    if invalid_paths:
        print(
            "\nWarning: The following paths are not PDF files "
            "and will not be processed:"
        )
        for path in invalid_paths:
            print(f"  - {path}")

    # abort program if no valid files coudld be found
    if not file_paths:
        raise UserError("None of the provided paths point to valid PDF files.")

    # could be list(file_paths) if order is not that important
    return sorted(file_paths)
