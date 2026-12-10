from pathlib import Path

from errors import UserError
from extractor.text.model import RawExtraction


class MarkerExtractor:
    def __init__(self):
        self._converter = None

    # create converter (and load models) only the first time this is called
    def _get_converter(self):
        if self._converter is None:
            try:
                from marker.converters.pdf import PdfConverter  # type: ignore[import-not-found]
                from marker.models import create_model_dict  # type: ignore[import-not-found]
            except ImportError as e:
                raise UserError("Marker is not installed or could not be found!") from e
            self._converter = PdfConverter(
                artifact_dict=create_model_dict(),
                config={"disable_ocr": True},
            )

        return self._converter

    def extract(self, pdf_path: Path) -> RawExtraction:
        converter = self._get_converter()
        from marker.output import text_from_rendered  # type: ignore[import-not-found]

        rendered = converter(str(pdf_path))
        # returns (markdown_text, file_extension, images), only text is used
        text, _, _ = text_from_rendered(rendered)

        metadata = getattr(rendered, "metadata", None) or {}
        page_stats = metadata.get("page_stats")
        return RawExtraction(
            text=text,
            content_format="markdown",
            page_count=len(page_stats) if page_stats is not None else None,
            metadata=metadata,
        )
