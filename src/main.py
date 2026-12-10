import json
import sys
import time
from pathlib import Path

from cli.arguments import parse_arguments
from cli.config import build_config
from errors import UnknownPluginError, UserError
from extractor.schema.reduce import default_target_class, get_response_schema
from extractor.text.extract import extract_pdfs
from llm_api_caller import manager
from prompt.prompt_fusion import prompt_fusion
from validator.schema import validate_answer


def run():
    args = parse_arguments()

    config = build_config(args)
    print("\npost config_build")
    print(config)  # for debug purposes only

    # extract information from pdf via given library
    extracted_files = extract_pdfs(config.pdf)

    # init and load llm caller
    try:
        # manager = Plugin_manager()
        plugin_cls = manager.get(config.llm.plugin_name)
    except UnknownPluginError as e:
        sys.exit(str(e))

    api_caller = plugin_cls(config.llm)  # TODO extra param

    # reduce schema by given class
    response_schema = get_response_schema(config.schema_config)
    prompt = prompt_fusion(
        prompt_path=Path(__file__).resolve().parent / "prompt" / "prompt.txt",
        schema=response_schema,
        files=extracted_files,
    )

    print("calling LLM...")  # Temporary
    start = time.perf_counter()
    result = api_caller.call_api(prompt, response_schema=response_schema)

    # check answer against the LinkML schema (first target class or tree_root)
    schema_config = config.schema_config
    target_classes = schema_config.target_class or [
        default_target_class(schema_config.schema_path)
    ]
    validation = validate_answer(
        result["answer"], str(schema_config.schema_path), target_classes[0]
    )
    end1 = time.perf_counter()
    # Temp
    output_folder = Path("LLM_output_no_repair_attempt")
    output_folder.mkdir(parents=True, exist_ok=True)
    output_file = output_folder / "answer.json"
    with output_file.open("w", encoding="utf-8") as f:
        json.dump(result["answer"], f, indent=2, ensure_ascii=False)
    # Temp

    while not validation["valid"]:
        if config.llm.retry_attempts_llm_call <= 0:
            break
            # TODO
            # print some note for teh User / error
            # what schould happen if the schema is sill invalid after the last try
        prompt_retry = prompt_fusion(
            Path("prompt") / "repair_prompt.txt",
            response_schema,
            extracted_files,
            validation["errors"],
        )
        response_retry = api_caller.call_api(prompt_retry)
        validation_retry = validate_answer(
            response_retry["answer"], str(schema_config.schema_path), target_classes[0]
        )
        validation = validation_retry
        config.llm.retry_attempts_llm_call = config.llm.retry_attempts_llm_call - 1

        # Temp
        output_folder = Path("LLM_output_after_repair")
        output_folder.mkdir(parents=True, exist_ok=True)
        output_file = output_folder / "answer.json"
        with output_file.open("w", encoding="utf-8") as f:
            json.dump(response_retry["answer"], f, indent=2, ensure_ascii=False)
    end2 = time.perf_counter()
    print(f"firstcall: <{start - end1:.4f}>")
    print(f"after retry: <{start - end2:.4f}>")

    # TODO retry with errors in prompt if not valid
    # TODO save json (if valid)

    # print rep in the terminal Temporary
    # print("\n--- ANSWER ---")
    # print(json.dumps(result["answer"], indent=4, ensure_ascii=False))
    print("\n--- REASONING ---")
    print(result["reasoning"])
    print("\n--- TOKEN USAGE ---")
    print(f"Prompt tokens:     {result['prompt_tokens']}")
    print(f"Completion tokens: {result['completion_tokens']}")
    print(f"Total tokens:      {result['total_tokens']}")
    print("\n--- VALIDATION ---")
    if validation["valid"]:
        print("OK")
    for error in validation["errors"]:
        print(f"{error['path']}: {error['message']}")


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
