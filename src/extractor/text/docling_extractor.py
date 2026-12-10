from pathlib import Path

from errors import UserError
from extractor.text.model import RawExtraction


class DoclingExtractor:
    def __init__(self):
        self._converter = None

    # create converter object only the first time this is called
    def _get_converter(self):
        if self._converter is None:
            try:
                from docling.document_converter import DocumentConverter  # type: ignore[import-not-found]
            except ImportError as e:
                raise UserError(
                    "Docling is not installed or could not be found!"
                ) from e
            self._converter = DocumentConverter()

        return self._converter

    def extract(self, pdf_path: Path) -> RawExtraction:
        document = self._get_converter().convert(str(pdf_path)).document
        origin = getattr(document, "origin", None)
        return RawExtraction(
            text=document.export_to_markdown(),
            content_format="markdown",
            page_count=len(document.pages),
            metadata=origin.model_dump(mode="json") if origin else {},
        )
