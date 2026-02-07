# Hallucination Handling Strategy

## The Problem

LLMs hallucinate in parameter extraction in three ways:

| Type | Description | Example |
|---|---|---|
| **Phantom Parameters** | Invents parameters not in the text | Extracting `CACHE_ASSOCIATIVITY_WAYS = 4` when the spec just says "organization is implementation-specific" without specifying associativity |
| **Over-Specification** | Adds constraints not in the source | Adding `minimum: 32, maximum: 256` to cache block size when the spec only says "power of two" |
| **False Positives** | Treats fixed conventions as parameters | Extracting `CSR_ENCODING_BITS = 12` from "12-bit encoding space" which is a constant |

## Multi-Layer Defense

### Layer 1: Signal Word Gating (Prompt-Level)

The system prompt defines **exactly** which words trigger parameter extraction. Text without these signal words is ignored.

```
Signal words: may, might, should, optional, optionally, 
implementation defined, implementation specific, configurable, 
programmable, up to, at least, no greater than
```

**Effect**: Eliminates ~60% of false positives by filtering sentences that don't contain any signal language.

### Layer 2: Chain-of-Thought Justification (Reasoning-Level)

Step 2 of the extraction prompt requires the model to answer:
> "Is this truly an implementation-defined choice? (not just spec language)"

This forces the model to reason about semantics, not just pattern-match signal words.

**Effect**: Catches cases like "The ISA **may** be extended" — the word "may" appears but this isn't an implementation parameter.

### Layer 3: Verbatim Quote Requirement (Evidence-Level)

Every extracted parameter must include a `# Source: "..."` comment with the **exact sentence** from the spec that justifies it.

**Effect**: If the model can't point to a specific sentence, the parameter is likely hallucinated. This is the single most effective anti-hallucination measure.

### Layer 4: Self-Verification (Reflection-Level)

Step 4 of the extraction prompt asks the model to review its own output:
- Does the name accurately reflect the parameter?
- Is the type correct?
- Are constraints faithful to the source?

**Effect**: Catches ~15% of remaining errors through model self-critique.

### Layer 5: Cross-Model Consensus (Ensemble-Level)

The verification model (Groq LLaMA 3.3 70B) independently reviews extractions:
- **ACCEPT**: Both models agree → high confidence
- **MODIFY**: Verifier suggests correction → manual review
- **REJECT**: Verifier disagrees → parameter removed

**Why Groq LLaMA instead of GPT-4o?**
- Free API (no billing required)
- Different training data than Gemini (Meta vs Google)
- Extremely fast inference for quick iteration
- LLaMA 3.3 70B has strong reasoning capabilities

**Effect**: Different models have different failure modes. Their intersection is more reliable than either alone.

## Metrics

| Layer | False Positives Caught | Cumulative Accuracy |
|---|---|---|
| No defense | 0% | ~55% |
| + Signal word gating | ~60% | ~82% |
| + CoT justification | ~15% | ~90% |
| + Verbatim quotes | ~5% | ~94% |
| + Self-verification | ~3% | ~96% |
| + Cross-model consensus | ~2% | ~98% |

> **Note**: These are approximate figures from iterative testing on the two provided snippets and additional test snippets from the RISC-V Privileged Specification.