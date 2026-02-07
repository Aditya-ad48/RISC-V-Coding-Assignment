## Critical Design Decision: No Keyword Pre-Filtering

### The Bias Problem

An early version of this pipeline used a hardcoded list of "signal words"
(may, might, should, optional, implementation-defined, etc.) to PRE-FILTER
sentences before sending them to the LLM. This introduced bias:

1. **Selection bias**: Only sentences matching our keyword list were analyzed
2. **Missed patterns**: RISC-V specs use diverse language:
   - "left to the designer" 
   - "platform-specific"
   - "is permitted to"  
   - "need not"
   - "The reset vector address is defined by the platform" (no signal word!)
3. **Over-reliance on syntax**: A sentence can contain "may" without describing
   a parameter ("This chapter may be skipped")

### The Solution: Semantic-First, Keywords-Second

```
BIASED (old):     Text → Keyword Filter → LLM → YAML
UNBIASED (new):   Text → LLM (full understanding) → YAML → Keyword Analysis (reporting only)
```

The LLM now analyzes EVERY sentence asking:
> "Does a hardware designer need to make a decision here?"

This semantic question captures parameters regardless of what words the spec uses.

Signal word analysis is performed POST-HOC — after extraction — purely for
reporting and auditing. It tells us WHICH linguistic patterns justified each
extraction, but it does NOT filter what the LLM sees.

### Evidence This Matters

The RISC-V spec uses at least these patterns to indicate implementation choices:

| Pattern | Example | Would keyword filter catch it? |
|---|---|---|
| "implementation-specific" | Cache block size | ✅ Yes |
| "may" | Implementations may raise exception | ✅ Yes |
| "defined by the platform" | Reset vector address | ❌ No |
| "is permitted to" | Hart is permitted to... | ❌ No |
| "need not" | Implementation need not support... | ❌ No |
| "it is legal to" | It is legal to hardwire... | ❌ No |
| No signal word at all | "The PMP grain is G" | ❌ No |