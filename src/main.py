import sys
import time
from pathlib import Path

from cli.arguments import parse_arguments
from cli.config import build_config
from errors import UnknownPluginError, UserError
from extractor.schema.reduce import default_target_class, get_response_schema
from extractor.text.extract import extract_pdfs
from llm_api_caller import manager
from llm_api_caller.retry import call_retry
from prompt.prompt_fusion import prompt_fusion
from save_output import save_json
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
    # temp save json befor validation
    save_json(
        result["answer"],
        config.output.output_dir / "answer.json",
    )

    end1 = time.perf_counter()

    if not validation ["valid"]:
        response_retry, Validation = call_retry(
            api_caller=api_caller,
            result=result,
            validation=validation,
            response_schema=response_schema,
            schema_path=str(schema_config.schema_path),
            target_class=target_classes[0],
            extracted_files=extracted_files,
            retry_attempts=config.llm.retry_attempts_llm_call,
        )
        # Temp
        save_json(
            response_retry["answer"],
            config.output.output_dir / "answer.json",
            suffix="retry",
        )
        if not Validation["valid"]:
            save_json(
                Validation["errors"],
                config.output.output_dir / "answer.json",
                suffix="retry_invalid",
            )

    end2 = time.perf_counter()
    print(f"firstcall: <{start - end1:.4f}>")
    print(f"after retry: <{start - end2:.4f}>")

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
