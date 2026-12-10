import json
import sys

from cli.arguments import parse_arguments
from cli.config import build_config
from errors import UserError
from extractor.schema.reduce import get_response_schema
from extractor.text.extract import extract_pdfs
from llm_api_caller import manager
from llm_api_caller.errors_plugin_caller import UnknownPluginError


def run():
    args = parse_arguments()

    config = build_config(args)
    print("\npost config_build")
    print(config)  # for debug purposes only

    # extract information from pdf via given library
    report = extract_pdfs(config.pdf)
    # errors/failures are not passed, noted in output
    extracted_files = {doc.file_name: doc.content for doc in report.usable_documents}

    # init and load llm caller
    try:
        # manager = Plugin_manager()
        plugin_cls = manager.get(config.llm.plugin_name)
    except UnknownPluginError as e:
        sys.exit(str(e))

    api_caller = plugin_cls(config.llm)  # TODO extra param

    # TODO
    #   - Prompt
    #   - fuse Prompt, schema class and extrated text

    # prompt_path = Path("prompt") / "prompt.txt"  # Temporary
    # prompt = prompt_path.read_text(encoding="utf-8")  # Temporary
    prompt = ""
    prompt = f"{prompt}\n\nText:\n{extracted_files}"  # Temporary

    # reduce schema by given class
    response_schema = get_response_schema(config.schema_config)

    print("calling LLM...")  # Temporary
    result = api_caller.call_api(prompt, response_schema=response_schema)

    # TODO save json

    # print rep in the terminal Temporary
    print("\n--- ANSWER ---")
    print(json.dumps(result["answer"], indent=4, ensure_ascii=False))
    print("\n--- REASONING ---")
    print(result["reasoning"])
    print("\n--- TOKEN USAGE ---")
    print(f"Prompt tokens:     {result['prompt_tokens']}")
    print(f"Completion tokens: {result['completion_tokens']}")
    print(f"Total tokens:      {result['total_tokens']}")


def main():
    # catch and handle all user induced errors
    try:
        run()
    except UserError as e:
        print(f"\nERROR >>> {e}", file=sys.stderr)
        print("  ---->   exiting ...", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
