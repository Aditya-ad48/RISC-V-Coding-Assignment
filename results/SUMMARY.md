# Extraction Results Summary

## Snippet 1: Privileged Spec 19.3.1 (Cache Management Operations)

**Parameters Extracted: 3**

| Parameter | Type | Description |
|---|---|---|
| `CACHE_CAPACITY` | integer | Implementation-specific cache capacity |
| `CACHE_ORGANIZATION` | string | Implementation-specific cache organization |
| `CACHE_BLOCK_SIZE` | integer | System-wide cache block size (power-of-two, uniform) |

**Key Signal Phrase**: "implementation-specific"

**Extension**: Zicbom (Cache Block Management Operations)

---

## Snippet 2: Privileged Spec 2.1 (CSR Address Mapping)

**Parameters Extracted: 0**

**Reasoning**: The phrase "up to 4,096 CSRs" describes a fixed architectural
limit determined by the 12-bit encoding space (2^12 = 4096), NOT an
implementation choice. Both LLMs correctly identified this as a false positive.

**Key Learning**: "up to" doesn't always indicate a parameter — context matters.

---

## Validation Status

| File | Parameters | Valid | Warnings |
|---|---|---|---|
| `all_parameters.yaml` | 3 | ✅ 3/3 | 1 (string without enum) |
| `snippet1_*.yaml` | 3 | ✅ 3/3 | 1 (string without enum) |
| `snippet2_*.yaml` | 0 | ✅ N/A | Intentionally empty |