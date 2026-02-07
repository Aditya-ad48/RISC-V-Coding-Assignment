"""
Standalone verification module.
Re-runs only the verification step on previously extracted results.

Usage:
  python src/verify.py
"""

import yaml
from pathlib import Path
from groq import Groq
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from utils import (
    check_api_keys,
    load_prompt,
    save_result,
    GROQ_API_KEY,
    RESULTS_DIR,
    SNIPPETS_DIR,
)

console = Console()


def load_extracted_results() -> list[dict]:
    """Load previously extracted YAML results."""
    results = []
    for yaml_file in sorted(RESULTS_DIR.glob("snippet*_*.yaml")):
        if "verification" in yaml_file.name:
            continue
        content = yaml_file.read_text()
        results.append({"filename": yaml_file.name, "content": content})
    return results


def load_snippets_for_verification() -> dict:
    """Load snippets indexed by snippet number."""
    snippets_file = SNIPPETS_DIR / "input_snippets.yaml"
    if not snippets_file.exists():
        # Use defaults
        from extract import get_default_snippets
        snippets = get_default_snippets()
    else:
        with open(snippets_file) as f:
            data = yaml.safe_load(f)
        snippets = data.get("snippets", [])

    return {i + 1: s for i, s in enumerate(snippets)}


def run_verification():
    """Re-run verification on all extracted results."""
    console.print(Panel.fit("🔍 RISC-V Parameter Verification (Standalone)", style="bold magenta"))

    check_api_keys()
    client = Groq(api_key=GROQ_API_KEY)
    system_prompt = load_prompt("system_prompts.txt")
    verification_template = load_prompt("verification_prompt.txt")

    results = load_extracted_results()
    snippets = load_snippets_for_verification()

    if not results:
        console.print("[yellow]No extracted results found. Run extract.py first.[/yellow]")
        return

    for result in results:
        filename = result["filename"]
        yaml_content = result["content"]

        # Extract snippet number from filename (e.g., snippet1_caches.yaml → 1)
        try:
            snippet_num = int(filename.split("snippet")[1].split("_")[0])
        except (IndexError, ValueError):
            console.print(f"[yellow]Skipping {filename} — can't determine snippet number[/yellow]")
            continue

        snippet_data = snippets.get(snippet_num)
        if not snippet_data:
            console.print(f"[yellow]Skipping {filename} — no matching snippet[/yellow]")
            continue

        console.print(f"\n{'─' * 50}")
        console.print(f"[bold]Verifying: {filename}[/bold]")

        # Skip if no parameters (comment-only files)
        if yaml_content.strip().startswith("#") and "$schema" not in yaml_content:
            console.print("  [dim]No parameters to verify (intentionally empty)[/dim]")
            continue

        prompt = verification_template.replace("{SPEC_SNIPPET}", snippet_data["text"])
        prompt = prompt.replace("{YAML_OUTPUT_FROM_FIRST_PASS}", yaml_content)

        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
            )
            verification = response.choices[0].message.content
            console.print(Panel(Markdown(verification), title="Verification", border_style="magenta"))

            # Save verification report
            report_name = filename.replace(".yaml", "_verification.md")
            save_result(report_name, f"# Verification Report\n\n{verification}")
        except Exception as e:
            console.print(f"  [red]❌ Verification failed: {e}[/red]")


if __name__ == "__main__":
    run_verification()