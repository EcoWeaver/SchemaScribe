import argparse
import json
from pathlib import Path

from grounding.ontology_mapping import get_available_databases


def parse_arguments():
    parser = argparse.ArgumentParser(
        prog="SchemaScribe",
        description="...",
        usage="%(prog)s [options]",
    )

    # path to config file (if no file is given, the default config is used)
    parser.add_argument("--config", type=Path, default=Path("config.toml"), help="...")

    # all options can be overridden or supplemented through command line arguments
    # input pdf files (as single / multiple files or whole dir ---> resolved later)
    parser.add_argument("--pdf-paths", nargs="+", type=Path, help="...")

    # input pdf files (as single / multiple files or whole dir ---> resolved later)
    parser.add_argument(
        "--recursive", "-r", action="store_true", default=None, help="..."
    )

    # name of pdf extraction library
    parser.add_argument(
        "--extractor",
        choices=["pymupdf", "docling", "marker"],
        help="...",
    )

    # input linkML / CAMO schema
    parser.add_argument("--schema-path", type=Path, help="...")

    # input JSON Schema (create own, use existing, use none)
    parser.add_argument(
        "--target-class",
        nargs="+",
        default=None,
        help="classes to extract, the first one is the root of the answer",
    )
    parser.add_argument(
        "--response-schema",
        type=Path,
        default=None,
        help="use an existing JSON Schema instead of generating one",
    )
    parser.add_argument(
        "--no-structured-output",
        action="store_true",
        default=None,
        help="send no JSON Schema to the LLM",
    )

    # llm model informations (accessed via api)
    parser.add_argument("--plugin-name", type=str)
    parser.add_argument(
        "--provider",
        choices=["openai", "anthropic", "gemini"],
        help="API format",
    )
    parser.add_argument(
        "--base-url",
        help="Base URL is the API URL used to call your LLM model.",
    )
    parser.add_argument("--api-key", help="Your access key")
    parser.add_argument("--model-name")
    parser.add_argument("--temperature", type=float)
    parser.add_argument("--max-tokens", type=int)
    parser.add_argument("--top-p", type=float)
    parser.add_argument("--timeout-llm", type=int, help="in seconds")
    parser.add_argument("--max-retries", type=int)
    parser.add_argument("--extra-params", type=json_dict)

    # grounding
    parser.add_argument(
        "--databases",
        nargs="+",
        choices=get_available_databases(),
        default=None,
        help="List of databases used for mapping entities to ontologies. "
        "(if this is empty, all available databases are queried)",
    )

    # output format
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument(
        "--output-format", choices=["csv", "yaml", "json", "rdf"], help="..."
    )

    args = parser.parse_args()

    return args


def json_dict(text: str) -> dict:
    try:
        value = json.loads(text)
    except json.JSONDecodeError as e:
        raise argparse.ArgumentTypeError(f"invalid JSON: {e}") from e
    if not isinstance(value, dict):
        raise argparse.ArgumentTypeError("must be a JSON object, e.g. '{\"key\": 1}'")
    return value
