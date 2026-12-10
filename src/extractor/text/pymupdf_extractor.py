from pathlib import Path

from errors import UserError
from extractor.text.model import RawExtraction


class PyMuPdfExtractor:
    # lazy import of the library the first time this class is called
    def __init__(self):
        try:
            import pymupdf  # type: ignore[import-not-found]
        except ImportError as e:
            raise UserError("Pymupdf is not installed or could not be found!") from e

        self._pymupdf = pymupdf

    def extract(self, pdf_path: Path) -> RawExtraction:
        with self._pymupdf.open(str(pdf_path)) as doc:
            # rapidocr package is needed for ocr usage if wanted
            text = doc.to_markdown(use_ocr=False)  # type: ignore[attr-defined]
            return RawExtraction(
                text=text,
                content_format="markdown",
                page_count=doc.page_count,
                metadata=dict(doc.metadata or {}),
            )
