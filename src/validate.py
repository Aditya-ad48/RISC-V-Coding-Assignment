"""
YAML Schema Validator for extracted parameters.
Validates output against the riscv-unified-db param_schema.json structure.

Usage:
  python src/validate.py
"""

import yaml
import sys
from pathlib import Path
from rich.console import Console
from rich.table import Table

from utils import RESULTS_DIR, REQUIRED_FIELDS

console = Console()

# ── Extended validation rules ──────────────────────────────

VALID_SCHEMA_TYPES = {"boolean", "integer", "string", "array"}
NAME_PATTERN = r"^[A-Z][A-Z0-9_]*$"


def validate_parameter(param: dict, source_file: str) -> list[str]:
    """
    Validate a single parameter against param_schema.json rules.

    Returns list of error/warning messages.
    """
    import re

    issues = []
    name = param.get("name", "<missing>")

    # Check required fields
    missing = REQUIRED_FIELDS - set(param.keys())
    if missing:
        issues.append(f"MISSING required fields: {missing}")

    # Check $schema value
    if param.get("$schema") != "param_schema.json#":
        issues.append(f"$schema should be 'param_schema.json#', got '{param.get('$schema')}'")

    # Check kind value
    if param.get("kind") != "parameter":
        issues.append(f"kind should be 'parameter', got '{param.get('kind')}'")

    # Check name format (UPPER_SNAKE_CASE)
    if "name" in param:
        if not re.match(NAME_PATTERN, param["name"]):
            issues.append(f"name '{param['name']}' is not UPPER_SNAKE_CASE")

    # Check schema.type
    schema = param.get("schema", {})
    if isinstance(schema, dict):
        schema_type = schema.get("type")
        if schema_type and schema_type not in VALID_SCHEMA_TYPES:
            issues.append(f"schema.type '{schema_type}' not in {VALID_SCHEMA_TYPES}")

        # Check enum is present for string types
        if schema_type == "string" and "enum" not in schema:
            issues.append("WARNING: string type without enum — consider adding allowed values")

    # Check definedBy structure
    defined_by = param.get("definedBy", {})
    if isinstance(defined_by, dict):
        if "extension" not in defined_by:
            issues.append("definedBy should contain 'extension' key")
        else:
            ext = defined_by["extension"]
            if isinstance(ext, dict):
                if "name" not in ext and "allOf" not in ext and "anyOf" not in ext:
                    issues.append("definedBy.extension should have 'name', 'allOf', or 'anyOf'")

    # Check description is non-empty
    desc = param.get("description", "")
    if isinstance(desc, str) and len(desc.strip()) < 10:
        issues.append("WARNING: description is very short — consider adding more detail")

    return issues


def validate_all_results():
    """Validate all YAML files in the results directory."""
    console.print("[bold]🔍 Validating extracted parameters against param_schema.json\n[/bold]")

    yaml_files = sorted(RESULTS_DIR.glob("*.yaml"))
    if not yaml_files:
        console.print("[yellow]No YAML files found in results/[/yellow]")
        return

    total_params = 0
    total_valid = 0
    total_warnings = 0
    total_errors = 0

    # Results table
    table = Table(title="Validation Results")
    table.add_column("File", style="cyan")
    table.add_column("Parameter", style="white")
    table.add_column("Status", style="green")
    table.add_column("Issues", style="yellow")

    for yaml_file in yaml_files:
        if "verification" in yaml_file.name:
            continue

        content = yaml_file.read_text()

        # Skip comment-only files (intentionally empty)
        lines = [l for l in content.strip().split("\n") if l.strip() and not l.strip().startswith("#")]
        if not lines:
            table.add_row(yaml_file.name, "(no parameters)", "✅ OK", "Intentionally empty")
            continue

        try:
            documents = list(yaml.safe_load_all(content))
        except yaml.YAMLError as e:
            table.add_row(yaml_file.name, "—", "❌ ERROR", f"YAML parse error: {e}")
            total_errors += 1
            continue

        for doc in documents:
            if doc is None:
                continue

            total_params += 1
            name = doc.get("name", "<unnamed>")
            issues = validate_parameter(doc, yaml_file.name)

            errors = [i for i in issues if not i.startswith("WARNING")]
            warnings = [i for i in issues if i.startswith("WARNING")]

            if not errors:
                total_valid += 1
                status = "✅ VALID"
            else:
                total_errors += len(errors)
                status = "❌ INVALID"

            total_warnings += len(warnings)
            all_issues = "; ".join(issues) if issues else "—"
            table.add_row(yaml_file.name, name, status, all_issues)

    console.print(table)
    console.print(f"\n📊 Summary: {total_valid}/{total_params} valid, "
                  f"{total_errors} errors, {total_warnings} warnings")

    if total_errors > 0:
        sys.exit(1)


if __name__ == "__main__":
    validate_all_results()