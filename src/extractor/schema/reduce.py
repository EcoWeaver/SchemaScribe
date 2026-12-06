import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml
from linkml.generators.jsonschemagen import JsonSchemaGenerator
from linkml_runtime.utils.schemaview import SchemaView

from cli.config import SchemaConfig
from errors import UserError

# output folder for generated schemas (<repo>/data/schemas)
SCHEMA_OUT_DIR = Path(__file__).parents[3] / "data" / "schemas"


# use the tree_root class of the schema if no target class is given
def default_target_class(schema_path: Path) -> str:

    sv = SchemaView(str(schema_path))
    roots = [c.name for c in sv.all_classes().values() if c.tree_root]
    if not roots:
        raise UserError(
            f"No target class given and '{schema_path.name}' has no tree_root class"
        )
    return roots[0]


# gather classes and enums of the target classes
def collect_elements(
    sv: SchemaView, target_classes: list[str]
) -> tuple[set[str], set[str], set[str]]:

    all_classes = sv.all_classes()
    all_enums = sv.all_enums()

    for name in target_classes:
        if name not in all_classes:
            raise UserError(
                f"Class '{name}' not found in schema. Available: {sorted(all_classes)}"
            )

    classes: set[str] = set()
    enums: set[str] = set()
    slots: set[str] = set()
    todo = list(target_classes)

    while todo:
        name = todo.pop()
        if name in classes:
            continue
        classes.add(name)

        # add parent classes
        todo.extend(sv.class_ancestors(name))

        # follow slot ranges to other classes and enums
        for slot in sv.class_induced_slots(name):
            slots.add(slot.name)
            for rng in sv.slot_range_as_union(slot):
                if rng in all_classes:
                    todo.append(rng)
                elif rng in all_enums:
                    enums.add(rng)

    return classes, enums, slots


# create reduced LinkML schema that only contains the elements needed
def reduce_schema(schema_path: Path, target_classes: list[str], out_dir: Path) -> Path:

    sv = SchemaView(str(schema_path))
    classes, enums, slots = collect_elements(sv, target_classes)

    schema = yaml.safe_load(schema_path.read_text(encoding="utf-8"))
    for key, keep in (("classes", classes), ("enums", enums), ("slots", slots)):
        if key in schema:
            schema[key] = {k: v for k, v in schema[key].items() if k in keep}

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{schema_path.stem}__{'-'.join(target_classes)}.yaml"
    out_path.write_text(
        yaml.safe_dump(schema, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )

    return out_path


# convert reduced schema to JSON Schema
def build_json_schema(
    schema_path: Path, target_classes: list[str], out_dir: Path
) -> Path:

    reduced_path = reduce_schema(schema_path, target_classes, out_dir)

    json_schema = JsonSchemaGenerator(
        str(reduced_path), top_class=target_classes[0]
    ).serialize()

    out_path = reduced_path.with_suffix(".json")
    out_path.write_text(json_schema, encoding="utf-8")

    return out_path


def load_json_schema(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


# decide which JSON Schema is sent to the LLM
def get_response_schema(config: SchemaConfig) -> dict | None:

    if config.no_structured_output:
        return None

    if config.response_schema:
        return load_json_schema(config.response_schema)

    target_classes = config.target_class or [default_target_class(config.schema_path)]
    json_path = build_json_schema(config.schema_path, target_classes, SCHEMA_OUT_DIR)
    print(f"JSON Schema: {json_path}")

    return strip_rules(load_json_schema(json_path))


RULE_KEYS = ("if", "then", "else")


# remove rule conditions the server cannot enforce (if/then)
def strip_rules(node: Any) -> Any:

    if isinstance(node, list):
        return [strip_rules(item) for item in node]

    if not isinstance(node, dict):
        return node

    stripped = {}
    for key, value in node.items():
        if key in RULE_KEYS:
            continue
        stripped[key] = strip_rules(value)

    # remove empty allOf entries
    if "allOf" in stripped:
        remaining = [part for part in stripped["allOf"] if part]
        if remaining:
            stripped["allOf"] = remaining
        else:
            del stripped["allOf"]

    return stripped


# manually create a JSON Schema outside of the pipeline
if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="schema")
    parser.add_argument("schema", type=Path)
    parser.add_argument("--target-class", nargs="+", default=None)
    args = parser.parse_args()

    try:
        target_classes = args.target_class or [default_target_class(args.schema)]
        print(build_json_schema(args.schema, target_classes, SCHEMA_OUT_DIR))
    except UserError as e:
        sys.exit(f"ERROR >>> {e}")
