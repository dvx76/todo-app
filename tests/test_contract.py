"""Contract tests (lessons 7-8): does the code keep the promises of the contract?

openapi.yaml in the root of the repository is the contract we agreed on with
the Frontend module. FastAPI generates its own OpenAPI document from our code
(/openapi.json). Both must describe the same endpoints, status codes,
parameters and fields.
"""

from pathlib import Path
from typing import Any

import pytest
import yaml

from backend.main import app

CONTRACT_FILE = Path(__file__).parents[2] / "openapi.yaml"
CONTRACT = yaml.safe_load(CONTRACT_FILE.read_text())
GENERATED = app.openapi()

OPERATIONS = [
    (path, method)
    for path, item in CONTRACT["paths"].items()
    for method in item
    if method != "parameters"
]


def resolve(spec: dict[str, Any], node: dict[str, Any]) -> dict[str, Any]:
    """Follow a "$ref" such as "#/components/schemas/Todo" to what it points to."""
    while "$ref" in node:
        target = spec
        for part in node["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        node = target
    return node


def is_nullable(schema: dict[str, Any]) -> bool:
    # The contract writes `type: [string, "null"]`, FastAPI writes `anyOf`.
    types = schema.get("type", [])
    any_of = [option.get("type") for option in schema.get("anyOf", [])]
    return "null" in types or "null" in any_of


def shape(spec: dict[str, Any], schema: dict[str, Any]) -> Any:
    """The parts of a schema the frontend relies on: fields, required, nullable."""
    schema = resolve(spec, schema)
    if schema.get("type") == "array":
        return [shape(spec, schema["items"])]
    if "properties" in schema:
        properties = schema["properties"]
        return {
            "fields": sorted(properties),
            "required": sorted(schema.get("required", [])),
            "nullable": sorted(
                name
                for name, field in properties.items()
                if is_nullable(resolve(spec, field))
            ),
        }
    return schema.get("type")


def operation(spec: dict[str, Any], path: str, method: str) -> dict[str, Any]:
    return spec["paths"][path][method]


def parameters(spec: dict[str, Any], path: str, method: str) -> dict[str, Any]:
    """Parameter name -> (location, required). Includes path-level parameters."""
    found = spec["paths"][path].get("parameters", [])
    found = found + operation(spec, path, method).get("parameters", [])
    return {p["name"]: (p["in"], p.get("required", False)) for p in found}


@pytest.mark.parametrize(("path", "method"), OPERATIONS)
def test_endpoint_exists(path: str, method: str) -> None:
    assert method in GENERATED["paths"].get(path, {})


@pytest.mark.parametrize(("path", "method"), OPERATIONS)
def test_status_codes(path: str, method: str) -> None:
    promised = operation(CONTRACT, path, method)["responses"]
    documented = operation(GENERATED, path, method)["responses"]

    assert sorted(documented) == sorted(promised)


@pytest.mark.parametrize(("path", "method"), OPERATIONS)
def test_parameters(path: str, method: str) -> None:
    assert parameters(GENERATED, path, method) == parameters(CONTRACT, path, method)


@pytest.mark.parametrize(("path", "method"), OPERATIONS)
def test_request_body(path: str, method: str) -> None:
    promised = operation(CONTRACT, path, method).get("requestBody")
    documented = operation(GENERATED, path, method).get("requestBody")
    if promised is None:
        assert documented is None
    else:
        assert documented is not None
        promised_schema = promised["content"]["application/json"]["schema"]
        documented_schema = documented["content"]["application/json"]["schema"]
        assert shape(GENERATED, documented_schema) == shape(CONTRACT, promised_schema)


@pytest.mark.parametrize(("path", "method"), OPERATIONS)
def test_success_response_body(path: str, method: str) -> None:
    # Only the successful responses: for the errors we use FastAPI's own
    # formats, and the status codes are already checked above.
    for code, promised in operation(CONTRACT, path, method)["responses"].items():
        promised = resolve(CONTRACT, promised)
        if not code.startswith("2") or "content" not in promised:
            continue
        documented = operation(GENERATED, path, method)["responses"][code]

        promised_schema = promised["content"]["application/json"]["schema"]
        documented_schema = documented["content"]["application/json"]["schema"]
        assert shape(GENERATED, documented_schema) == shape(CONTRACT, promised_schema)
