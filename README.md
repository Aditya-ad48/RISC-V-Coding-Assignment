# 🏗️ RISC-V Architectural Parameter Extraction using LLMs

> AI-assisted extraction of architectural parameters from RISC-V ISA specification text, formatted as YAML conforming to the [riscv-unified-db](https://github.com/riscv/riscv-unified-db) parameter schema.

## 📋 Challenge Summary

This project implements a **dual-model LLM pipeline** to extract implementation-defined architectural parameters from RISC-V Privileged and Unprivileged specification snippets. The system:

1. **Analyzes** specification text using semantic understanding (no keyword pre-filtering)
2. **Extracts** structured parameter definitions using Chain-of-Thought prompting
3. **Validates** output against the official `param_schema.json` from `riscv/riscv-unified-db`
4. **Cross-verifies** using a second LLM to eliminate hallucinations

## 🧠 LLM Details

| Property | Primary Model | Verification Model |
|---|---|---|
| **Name** | Google Gemini 2.5 Flash | Groq LLaMA 3.3 70B |
| **Version** | `gemini-2.5-flash` | `llama-3.3-70b-versatile` |
| **Context Window** | 1,048,576 tokens | 128,000 tokens |
| **Temperature** | 0.1 (deterministic) | 0.1 (deterministic) |
| **Cost** | Free tier (1,500 req/day) | Free tier (6,000 req/day) |
| **Why chosen** | Massive context; excellent technical comprehension | Different training data; fast inference; free |

## 🔧 Prompt Engineering Techniques Used

| Technique | Purpose | Reference |
|---|---|---|
| **Role Prompting** | Set domain expert context | [docs/approach.md](docs/approach.md) |
| **Few-Shot In-Context Learning** | Ground model in exact output format | [prompts/system_prompts.txt](prompts/system_prompts.txt) |
| **Chain-of-Thought (CoT)** | Force step-by-step reasoning before extraction | [prompts/prompt_extractor.txt](prompts/prompt_extractor.txt) |
| **Schema-Constrained Output** | Prevent hallucination of YAML fields | [prompts/system_prompts.txt](prompts/system_prompts.txt) |
| **Self-Verification** | Model checks its own output against source | Step 4 of extraction prompt |
| **Cross-Model Consensus** | Second LLM verifies first LLM's output | [prompts/verification_prompt.txt](prompts/verification_prompt.txt) |

## 📂 Repository Structure

```
RISC-V Coding Assignment/
├── README.md                          # This file
├── requirements.txt                   # Python dependencies
├── .env.example                       # Environment variables template
├── docs/
│   ├── approach.md                    # Detailed methodology write-up
│   ├── prompt_evaluation.md           # How prompts were developed & refined
│   ├── hallunication_handling.md      # Strategies for false positive prevention
│   └── llm_details.md                 # Full LLM specifications & comparison
├── prompts/
│   ├── system_prompts.txt             # System prompt for both models
│   ├── prompt_extractor.txt           # Main CoT extraction prompt
│   └── verification_prompt.txt        # Cross-model verification prompt
├── src/
│   ├── extract.py                     # Main extraction pipeline
│   ├── verify.py                      # Cross-model verification module
│   ├── validate.py                    # YAML schema validation
│   └── utils.py                       # Helpers & config
├── results/
│   ├── snippet1_*.yaml                # Extracted: Priv Spec 19.3.1
│   ├── snippet2_*.yaml                # Analysis: Priv Spec 2.1
│   └── all_parameters.yaml            # Combined output
└── snippets/
    └── input_snippets.yaml            # Input specification snippets
```

## 🚀 Quick Start

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd "RISC-V Coding Assignment"

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up API keys (both are FREE)
cp .env.example .env
# Edit .env with your API keys:
#   - Gemini: https://aistudio.google.com/apikey
#   - Groq: https://console.groq.com/keys

# 5. Run the extraction pipeline
python src/extract.py

# 6. Validate output YAML
python src/validate.py
```

## 📊 Results Summary

| Snippet | Source | Parameters Found | Confidence |
|---|---|---|---|
| Snippet 1 | Priv Spec 19.3.1 (Caches) | 3 parameters | High ✅ |
| Snippet 2 | Priv Spec 2.1 (CSR Address) | 0 parameters | High ✅ |

### Extracted Parameters (Snippet 1):
- `CACHE_CAPACITY` — Implementation-specific cache capacity (integer)
- `CACHE_ORGANIZATION` — Implementation-specific cache organization (string)
- `CACHE_BLOCK_SIZE` — System-wide cache block size (integer, minimum: 1)

### Why Snippet 2 Has No Parameters:
The text "up to 4,096 CSRs" describes a **fixed architectural limit** (12-bit encoding space), not an implementation choice. The LLM correctly identified this as a false positive and extracted no parameters.

## 🔗 References

- [riscv/riscv-unified-db](https://github.com/riscv/riscv-unified-db) — Target schema and existing parameters
- [param_schema.json](https://github.com/riscv/riscv-unified-db/blob/main/spec/schemas/param_schema.json) — Official JSON schema