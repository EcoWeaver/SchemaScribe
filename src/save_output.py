import json
from pathlib import Path
from typing import Any, Literal


def save_json(
    data: Any,
    output_path: Path,
    suffix: Literal["normal", "retry", "retry_invalid"] = "normal",
) -> Path:

    output_path.parent.mkdir(parents=True, exist_ok=True)

    if suffix != "normal":
        output_path = output_path.with_name(
            f"{output_path.stem}_{suffix}{output_path.suffix}"
        )

    file_path = output_path
    counter = 1

    while file_path.exists():
        file_path = output_path.with_name(
            f"{output_path.stem}_{counter}{output_path.suffix}"
        )
        counter += 1

    with file_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    return file_path
