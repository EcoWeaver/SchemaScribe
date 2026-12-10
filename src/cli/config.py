import tomllib
from pathlib import Path
from typing import Any, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticUndefined

from errors import UserError
from grounding.ontology_mapping import get_available_databases


class PdfConfig(BaseModel):
    pdf_paths: list[Path]
    recursive: bool = False
    extractor: Literal["pymupdf", "docling", "marker"] = "pymupdf"


class SchemaConfig(BaseModel):
    schema_path: Path

    # use existing schema, create one through extraction by class, or use None
    no_structured_output: bool = False
    response_schema: Path | None = None
    target_class: list[str] | None = None

    @model_validator(mode="after")
    def validate_options(self) -> Self:
        # if this is true, ignore the other 2 settings
        if self.no_structured_output:
            self.response_schema = None
            self.target_class = None
        elif (self.response_schema is None) == (self.target_class is None):
            raise ValueError("Either response_schema OR target_class must be provided.")
        return self


class LLMConfig(BaseModel):
    plugin_name: str = "litellm"

    provider: Literal["openai", "anthropic", "gemini"] = "openai"
    base_url: str
    # TODO: we could use SecretStr from pydantic
    # ---> accessed via config.api_key.get_secret_value()
    api_key: str
    model_name: str

    temperature: float = 0.7
    max_tokens: int | None = None
    top_p: float | None = None

    timeout_llm: int = 1200
    max_retries: int = 2

    extra_params: dict[str, Any] = {}


class GroundingConfig(BaseModel):
    databases: list[str] | None = None

    @field_validator("databases")
    @classmethod
    def validate_database(cls, value: list[str] | None) -> list[str] | None:
        print("validation")
        print(value)
        if value is None:
            return value
        choices = get_available_databases()
        invalid_choices = [db for db in value if db not in choices]
        if invalid_choices:
            raise ValueError(
                "Please choose from the available databases for the ontology mapping!"
                f"\nList of invalid databases: {invalid_choices}"
                f"\nAvailable choices: {choices}"
            )
        return value


class OutputConfig(BaseModel):
    output_dir: Path
    output_format: Literal["csv", "yaml", "json", "rdf"] = "rdf"


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # to be annotated file(s)
    pdf: PdfConfig

    # schema
    # TODO: multiple files for multiple runs
    schema_config: SchemaConfig = Field(alias="schema")

    # llm
    llm: LLMConfig

    # grounding
    grounding: GroundingConfig

    # output
    output: OutputConfig


def build_config(args):
    # get skeleton dict like specified in Config model
    config = get_model_layout(Config)

    # read config toml file and fill values into config dict
    data = {}
    if not args.config.exists():
        raise UserError("Given path for config file does not exist!")
    with open(args.config, "rb") as f:
        try:
            data = tomllib.load(f)
        except tomllib.TOMLDecodeError as e:
            raise UserError(
                f"The given config file <{args.config}> contains incorrect TOML syntax!"
                f"\n{e}"
            ) from e

    print("data: ")
    print(data)
    for group, options in data.items():
        config[group].update(options)
    print("\nconfig")
    print(config)

    # override and supplement the config using the command line arguments
    for key, value in vars(args).items():
        if key == "config" or value is None:
            continue
        for group, options in config.items():
            if key in options:
                config[group][key] = value
                break
    print("\npost überschreiben: ")
    print(config)
    try:
        config = Config.model_validate(config)
    except ValidationError as e:
        errors = []
        for err in e.errors():
            loc = ".".join(str(loc) for loc in err["loc"])
            msg = err.get("ctx", {}).get("error", err["msg"])
            errors.append(f"{loc}\n  {msg}\n")

        error_message = "\n".join(errors)

        raise UserError(
            "The provided config does not meet the specification! "
            f" --->  {e.error_count()} validation errors:\n{error_message}"
        ) from e

    # check if given input paths are valid
    unvalidated_paths = config.pdf.pdf_paths + [
        path
        for path in [
            config.schema_config.schema_path,
            config.schema_config.response_schema,
        ]
        if path is not None
    ]
    validate_paths(unvalidated_paths)

    return config


def validate_paths(path_list: list[Path]):
    # collect all non existing paths
    missing_paths = [path for path in path_list if not path.exists()]

    if missing_paths:
        raise UserError(
            "The following paths could not be found:\n"
            + "\n".join(str(path) for path in missing_paths)
        )


def get_model_layout(model: type[BaseModel]) -> dict:
    data: dict[str, Any] = {}

    for name, field in model.model_fields.items():
        if field.alias:
            key = field.alias
        else:
            key = name

        if isinstance(field.annotation, type) and issubclass(
            field.annotation, BaseModel
        ):
            data[key] = get_model_layout(field.annotation)
        elif field.default is not PydanticUndefined:
            data[key] = field.default
        else:
            data[key] = None

    return data
