# Prompt Evolution: How the Prompts Were Developed and Refined

## Iteration 1: Naive Extraction (Rejected)

**Prompt**: "Extract all parameters from this RISC-V specification text."

**Problem**: The model hallucinated parameters, invented field names not in the schema, and couldn't distinguish between spec conventions and implementation choices.

**Example failure**: Given Snippet 2 (CSR addressing), it incorrectly extracted `CSR_ADDRESS_SPACE_SIZE = 4096` as a parameter, when this is actually a fixed constant in the spec.

## Iteration 2: Add Signal Words (Improved)

**Prompt**: Added explicit list of signal words (may, might, should, optional, implementation-defined).

**Improvement**: Model stopped extracting fixed constants. But it still produced inconsistent YAML structures.

**Remaining issue**: Output format varied — sometimes JSON, sometimes malformed YAML.

## Iteration 3: Schema-Constrained Output (Major Improvement)

**Prompt**: Added the exact `param_schema.json` fields and a real example from the riscv-unified-db repo (`VLEN.yaml`).

**Improvement**: 100% schema compliance. YAML output matched the repo's existing format exactly.

**Remaining issue**: Some false positives where the model extracted "parameters" from descriptive text that wasn't actually implementation-defined.

## Iteration 4: Chain-of-Thought (Final Version)

**Prompt**: Added 4-step CoT process:
1. Signal word scan (quote sentences verbatim)
2. Parameter identification (is this truly impl-defined?)
3. YAML extraction (schema-compliant output)
4. Self-verification (check against source)

**Improvement**: False positives dropped dramatically. The CoT step forces the model to justify each extraction with a direct quote, making it much harder to hallucinate.

## Iteration 5: Cross-Model Verification (Defense in Depth)

**Addition**: Second model (Groq LLaMA 3.3 70B) reviews the first model's output.

**Improvement**: Catches the remaining edge cases where Gemini's self-verification misses a subtle error. The two models have different training data (Google vs Meta), so their failure modes differ — their intersection is more reliable than either alone.

## Key Lessons Learned

1. **Few-shot examples from the actual target repo** are worth more than pages of instructions
2. **Requiring verbatim quotes** from the source text is the single most effective anti-hallucination measure
3. **Low temperature (0.1)** is critical for extraction tasks — creativity is the enemy here
4. **Negative examples matter**: Showing the model a snippet with NO parameters (Snippet 2) teaches it when NOT to extract
5. **Schema compliance is non-negotiable**: The model must see the exact schema, not a paraphrase of it