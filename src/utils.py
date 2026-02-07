"""
Utility functions and configuration for the RISC-V parameter extraction pipeline.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# ── Load environment variables ─────────────────────────────
load_dotenv()

# ── Constants ──────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).parent.parent
PROMPTS_DIR = PROJECT_ROOT / "prompts"
RESULTS_DIR = PROJECT_ROOT / "results"
SNIPPETS_DIR = PROJECT_ROOT / "snippets"

# Ensure output directories exist
RESULTS_DIR.mkdir(exist_ok=True)

# ── API Keys ───────────────────────────────────────────────
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")


def check_api_keys():
    """Verify that required API keys are set."""
    missing = []
    if not GEMINI_API_KEY:
        missing.append("GEMINI_API_KEY")
    if not GROQ_API_KEY:
        missing.append("GROQ_API_KEY")

    if missing:
        print(f"❌ Missing API keys: {', '.join(missing)}")
        print(f"   Please set them in {PROJECT_ROOT / '.env'}")
        print(f"   See {PROJECT_ROOT / '.env.example'} for template.")
        sys.exit(1)

    print("✅ API keys loaded successfully.")


def load_prompt(filename: str) -> str:
    """Load a prompt template from the prompts directory."""
    path = PROMPTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8")


def save_result(filename: str, content: str):
    """Save extraction result to the results directory."""
    path = RESULTS_DIR / filename
    path.write_text(content, encoding="utf-8")
    print(f"💾 Saved: {path}")


# ── YAML Schema Required Fields ────────────────────────────
REQUIRED_FIELDS = {
    "$schema",
    "kind",
    "name",
    "description",
    "long_name",
    "schema",
    "definedBy",
}


# ── Known signal patterns (for POST-HOC analysis, NOT filtering) ──
# These are used ONLY for validation/reporting AFTER the LLM extracts.
# The LLM is NOT constrained by these — it uses its own understanding.
KNOWN_SIGNAL_PATTERNS = [
    "may",
    "might",
    "should",
    "optional",
    "optionally",
    "implementation defined",
    "implementation specific",
    "implementation-specific",
    "implementation-defined",
    "configurable",
    "programmable",
    "up to",
    "at least",
    "no greater than",
    "platform-specific",
    "need not",
    "is permitted",
    "it is legal",
    "is not required",
    "left to",
]


def analyze_signal_words(text: str) -> dict:
    """
    POST-HOC analysis: Check which known signal patterns appear in text.
    This is for REPORTING only — NOT used to filter LLM input.

    Returns dict with found patterns and a flag for novel patterns.
    """
    text_lower = text.lower()
    found = [p for p in KNOWN_SIGNAL_PATTERNS if p in text_lower]

    return {
        "known_patterns_found": found,
        "has_known_patterns": len(found) > 0,
        "note": (
            "This analysis is post-hoc. The LLM extraction is NOT filtered "
            "by these patterns — they are used only for validation reporting."
        ),
    }