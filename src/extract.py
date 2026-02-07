"""
RISC-V Architectural Parameter Extraction Pipeline
===================================================

Dual-model approach:
  - Primary: Google Gemini 2.5 Flash (extraction via Chain-of-Thought)
  - Secondary: Groq LLaMA 3 (cross-verification)

Design principle: NO keyword-based pre-filtering. The LLM uses full
semantic understanding to identify parameters. Signal word analysis
is performed POST-HOC for reporting only.

"""

import yaml
from google import genai
from groq import Groq
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from utils import (
    check_api_keys,
    load_prompt,
    save_result,
    analyze_signal_words,
    GEMINI_API_KEY,
    GROQ_API_KEY,
    SNIPPETS_DIR,
    REQUIRED_FIELDS,
)

console = Console()

# ── Configure APIs ─────────────────────────────────────────


def setup_apis():
    gemini_client = genai.Client(api_key=GEMINI_API_KEY)
    groq_client = Groq(api_key=GROQ_API_KEY)
    return gemini_client, groq_client



# ── Load Prompts ───────────────────────────────────────────


def load_all_prompts() -> dict:
    """Load all prompt templates."""
    return {
        "system": load_prompt("system_prompts.txt"),
        "extraction": load_prompt("prompt_extractor.txt"),
        "verification": load_prompt("verification_prompt.txt"),
    }


# ── Step 1: Primary Extraction (Gemini Flash) ─────────────


def extract_parameters_gemini(
    gemini_client,
    snippet: str,
    section_ref: str,
    system_prompt: str,
    extraction_template: str,
) -> str:
    prompt = extraction_template.replace("{SPEC_SNIPPET}", snippet)
    prompt = prompt.replace("{SECTION_REFERENCE}", section_ref)

    full_prompt = (
        system_prompt
        + "\n\n"
        + prompt
    )

    response = gemini_client.models.generate_content(
    model="gemini-2.5-flash",
    contents=full_prompt,
    )


    return response.text



# ── Step 2: Cross-Model Verification (Groq LLaMA) ────────


def verify_parameters_groq(
    groq_client: Groq,
    snippet: str,
    extracted_yaml: str,
    system_prompt: str,
    verification_template: str,
) -> str:
    """
    Cross-verify extracted parameters using Groq's LLaMA 3.
    """
    prompt = verification_template.replace("{SPEC_SNIPPET}", snippet)
    prompt = prompt.replace("{YAML_OUTPUT_FROM_FIRST_PASS}", extracted_yaml)

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",  # Fast and capable
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
    )

    return response.choices[0].message.content


# ── Step 3: Validate YAML Structure ───────────────────────


def validate_yaml_output(yaml_str: str) -> list[dict]:
    """Parse YAML output and validate against param_schema.json required fields."""
    yaml_content = extract_yaml_from_response(yaml_str)

    if not yaml_content.strip():
        console.print("  [yellow]ℹ️  No YAML content found (may be intentional)[/yellow]")
        return []

    try:
        documents = list(yaml.safe_load_all(yaml_content))
    except yaml.YAMLError as e:
        console.print(f"  [red]❌ YAML parse error: {e}[/red]")
        return []

    validated = []
    for doc in documents:
        if doc is None:
            continue

        name = doc.get("name", "UNKNOWN")
        missing = REQUIRED_FIELDS - set(doc.keys())

        if missing:
            console.print(
                f"  [yellow]⚠️  Parameter '{name}' missing fields: {missing}[/yellow]"
            )
        else:
            console.print(f"  [green]✅ Parameter '{name}' — all required fields present[/green]")

        validated.append(doc)

    return validated


def extract_yaml_from_response(response: str) -> str:
    """Extract YAML content from LLM response that may contain reasoning text."""
    lines = response.split("\n")
    yaml_blocks = []
    current_block = []
    in_yaml_block = False
    in_generic_block = False

    # First pass: Look for ```yaml code blocks (preferred)
    for line in lines:
        stripped = line.strip()
        
        # Start of YAML code block
        if stripped.startswith("```yaml"):
            in_yaml_block = True
            current_block = []
            continue
        
        # Start of generic code block (might contain YAML)
        if stripped == "```" and not in_yaml_block and not in_generic_block:
            in_generic_block = True
            current_block = []
            continue
        
        # End of code block
        if stripped == "```" and (in_yaml_block or in_generic_block):
            if current_block:
                # Check if this block looks like YAML
                block_text = "\n".join(current_block)
                if "$schema:" in block_text or "name:" in block_text:
                    yaml_blocks.append(block_text)
            current_block = []
            in_yaml_block = False
            in_generic_block = False
            continue
        
        if in_yaml_block or in_generic_block:
            current_block.append(line)

    # If we found code blocks with YAML, return them
    if yaml_blocks:
        return "\n---\n".join(yaml_blocks)

    # Second pass: Extract YAML without code fences
    yaml_lines = []
    capture = False
    
    for line in lines:
        stripped = line.strip()
        
        # Stop capturing if we hit verification/step 4 sections
        if capture and any(marker in stripped for marker in [
            "**Step 4", "### Step 4", "## Step 4",
            "Self-Verification", "Verification:"
        ]):
            break
        
        # Skip markdown formatting before YAML starts
        if not capture:
            if stripped.startswith(("**", "###", "##", "# ", "*   ", "- [", "a)", "b)", "c)", "d)", "e)")):
                continue
            if stripped.startswith("- ") and "name:" not in stripped:
                continue
        
        # Start capturing at YAML indicators
        if stripped.startswith("$schema:") or stripped.startswith("# Source:") or stripped.startswith("kind:"):
            capture = True
        
        # Document separator
        if stripped == "---":
            if capture:
                yaml_lines.append(line)
            continue
        
        if capture:
            # Stop at markdown content
            if stripped.startswith(("*   ", "* ", "**", "- [x]", "- [ ]")):
                break
            yaml_lines.append(line)

    return "\n".join(yaml_lines)


# ── Load Input Snippets ───────────────────────────────────


def load_snippets() -> list[dict]:
    """Load specification snippets from the input YAML file."""
    snippets_file = SNIPPETS_DIR / "input_snippets.yaml"
    if not snippets_file.exists():
        console.print(f"[red]❌ Snippets file not found: {snippets_file}[/red]")
        console.print("[yellow]Using built-in default snippets...[/yellow]")
        return get_default_snippets()

    with open(snippets_file, "r") as f:
        data = yaml.safe_load(f)

    return data.get("snippets", [])


def get_default_snippets() -> list[dict]:
    """Return the two challenge snippets as defaults."""
    return [
        {
            "section": "Privileged Spec 19.3.1",
            "title": "Cache Management Operations — Cache Block",
            "text": (
                "Caches organize copies of data into cache blocks, each of which "
                "represents a contiguous, naturally aligned power-of-two (or NAPOT) "
                "range of memory locations. A cache block is identified by any of the "
                "physical addresses corresponding to the underlying memory locations. "
                "The capacity and organization of a cache and the size of a cache block "
                "are both implementation-specific, and the execution environment provides "
                "software a means to discover information about the caches and cache blocks "
                "in a system. In the initial set of CMO extensions, the size of a cache "
                "block shall be uniform throughout the system."
            ),
        },
        {
            "section": "Privileged Spec 2.1",
            "title": "CSR Address Mapping Convention",
            "text": (
                "The standard RISC-V ISA sets aside a 12-bit encoding space (csr[11:0]) "
                "for up to 4,096 CSRs. By convention, the upper 4 bits of the CSR address "
                "(csr[11:8]) are used to encode the read and write accessibility of the CSRs "
                "according to privilege level as shown in Table 1. The top two bits (csr[11:10]) "
                "indicate whether the register is read/write (00,01, or 10) or read-only (11). "
                "The next two bits (csr[9:8]) encode the lowest privilege level that can access "
                "the CSR."
            ),
        },
    ]


# ── Main Pipeline ─────────────────────────────────────────


def run_pipeline():
    """Execute the full extraction pipeline."""
    console.print(Panel.fit(
        "🏗️  RISC-V Parameter Extraction Pipeline\n"
        "   Design: Unbiased LLM extraction → Post-hoc signal analysis",
        style="bold blue",
    ))

    # Setup
    check_api_keys()
    gemini_client, groq_client = setup_apis()
    prompts = load_all_prompts()
    snippets = load_snippets()

    all_params = []
    all_yaml_parts = []

    for i, snippet in enumerate(snippets):
        section = snippet["section"]
        text = snippet["text"]
        title = snippet.get("title", section)

        console.print(f"\n{'═' * 70}")
        console.print(f"[bold]📄 Snippet {i + 1}: {title}[/bold]")
        console.print(f"   Section: {section}")
        console.print(f"{'═' * 70}")

        # POST-HOC signal word analysis (informational only, NOT a filter)
        signal_analysis = analyze_signal_words(text)
        if signal_analysis["known_patterns_found"]:
            console.print(f"\n  📊 Post-hoc signal analysis: found patterns {signal_analysis['known_patterns_found']}")
            console.print("  📊 (This does NOT filter the LLM — it uses full semantic understanding)")
        else:
            console.print("\n  📊 Post-hoc signal analysis: no known patterns found")
            console.print("  📊 (LLM will still analyze — it may find parameters we don't have patterns for)")

        # Step 1: Extract with Gemini (NO pre-filtering)
        console.print("\n  [bold cyan]📤 Step 1: Extracting with Gemini 2.5 Flash...[/bold cyan]")
        console.print("     (No keyword filter — LLM analyzes every sentence)")

        try:
            raw_response = extract_parameters_gemini(
                gemini_client, text, section, prompts["system"], prompts["extraction"]
            )
            console.print(Panel(raw_response, title="Gemini Output", border_style="cyan"))
        except Exception as e:
            console.print(f"  [red]❌ Gemini extraction failed: {e}[/red]")
            continue

        # Step 2: Verify with Groq LLaMA
        console.print("\n  [bold magenta]🔍 Step 2: Verifying with Groq LLaMA 3...[/bold magenta]")
        try:
            verification = verify_parameters_groq(
                groq_client, text, raw_response, prompts["system"], prompts["verification"]
            )
            console.print(Panel(Markdown(verification), title="Verification Report", border_style="magenta"))
        except Exception as e:
            console.print(f"  [yellow]⚠️  Verification skipped: {e}[/yellow]")
            verification = "Verification unavailable"

        # Step 3: Extract and Validate YAML
        console.print("\n  [bold green]✅ Step 3: Validating YAML structure...[/bold green]")
        
        # Extract clean YAML from response
        clean_yaml = extract_yaml_from_response(raw_response)
        
        # Prepare safe section name for filename
        safe_section = section.replace(" ", "_").replace(".", "_")
        
        if not clean_yaml.strip():
            console.print("  [yellow]ℹ️  No YAML content extracted (no parameters found)[/yellow]")
            # Save empty result with explanation comment
            empty_yaml = f"# No implementation-defined parameters found in {section}\n# This is intentional - the LLM determined no parameters exist.\n"
            save_result(f"snippet{i+1}_{safe_section}.yaml", empty_yaml)
            save_result(f"snippet{i+1}_verification.md", f"# Verification Report\n\n{verification}")
            continue
        
        params = validate_yaml_output(raw_response)

        if params:
            all_params.extend(params)
            all_yaml_parts.append(clean_yaml)  # Save clean YAML, not raw response
            
            # Save individual result - CLEAN YAML ONLY
            save_result(f"snippet{i+1}_{safe_section}.yaml", clean_yaml)
            save_result(f"snippet{i+1}_verification.md", f"# Verification Report\n\n{verification}")

    # Save combined output - CLEAN YAML ONLY
    if all_yaml_parts:
        combined = "\n---\n".join(all_yaml_parts)
        save_result("all_parameters.yaml", combined)
    else:
        save_result("all_parameters.yaml", "# No parameters extracted from any snippets\n")

    # Summary
    console.print(f"\n{'═' * 70}")
    console.print(
        f"[bold green]🎉 Done! Extracted {len(all_params)} parameters "
        f"from {len(snippets)} snippets.[/bold green]"
    )
    console.print(f"   Results saved to: results/")
    console.print(f"{'═' * 70}")


if __name__ == "__main__":
    run_pipeline()