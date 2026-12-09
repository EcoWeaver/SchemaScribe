import json
from pathlib import Path


def prompt_fusion(prompt_path: Path, schema: dict | str | None, files: dict) -> str:
    prompt = prompt_path.read_text(encoding="utf-8")

    if None:
        pass  # TODO => make an error that no
        # schema is provided or the class extrction had a mistake
    if not isinstance(schema, str):
        schema = json.dumps(schema, indent=2, ensure_ascii=False)
    return f"{prompt}\n\n\\Schema \n{schema}\n\nText:\n{files}"
