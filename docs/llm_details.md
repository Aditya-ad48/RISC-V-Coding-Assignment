# LLM Details

## Primary Model: Google Gemini 2.5 Flash

| Property | Value |
|---|---|
| **Full Name** | Gemini 2.5 Flash Preview |
| **API Identifier** | `gemini-2.5-flash-preview-05-20` |
| **Provider** | Google DeepMind |
| **Context Window** | 1,048,576 tokens (~750K words) |
| **Max Output Tokens** | 65,536 tokens |
| **Knowledge Cutoff** | Early 2025 |
| **Temperature Used** | 0.1 |
| **Top-P Used** | 0.95 |
| **API Endpoint** | Google AI Studio (generativelanguage.googleapis.com) |
| **Cost (Input)** | Free tier: 1,500 req/day |
| **Cost (Output)** | Free tier: included |
| **Structured Output** | Supports native JSON mode |
| **Why Chosen** | Largest free context window; excellent technical comprehension; zero-cost iteration |

### How to Get API Key
1. Go to [Google AI Studio](https://aistudio.google.com/apikey)
2. Sign in with Google account
3. Click "Create API Key"
4. Copy key to `.env` file as `GEMINI_API_KEY`

## Verification Model: Groq LLaMA 3.3 70B

| Property | Value |
|---|---|
| **Full Name** | LLaMA 3.3 70B Versatile |
| **API Identifier** | `llama-3.3-70b-versatile` |
| **Provider** | Groq (Meta's LLaMA hosted on Groq infrastructure) |
| **Context Window** | 128,000 tokens (~96K words) |
| **Max Output Tokens** | 32,768 tokens |
| **Knowledge Cutoff** | December 2023 |
| **Temperature Used** | 0.1 |
| **API Endpoint** | api.groq.com/openai/v1/chat/completions |
| **Cost** | Free tier: 6,000 req/day, 6,000 tokens/min |
| **Speed** | ~500 tokens/second (fastest inference available) |
| **Why Chosen** | Free API; different training data than Gemini; extremely fast inference |

### How to Get API Key
1. Go to [Groq Console](https://console.groq.com/keys)
2. Sign up / Sign in with Google or GitHub
3. Click "Create API Key"
4. Copy key to `.env` file as `GROQ_API_KEY`

## Why Two Models?

| Single Model Risk | Dual Model Solution |
|---|---|
| Model-specific biases | Different training → different biases cancel out |
| Correlated hallucinations | Independent verification catches shared blind spots |
| No confidence signal | Agreement = high confidence; disagreement = flag for review |
| Single point of failure | Redundancy in extraction pipeline |

## Model Pairing Rationale

| Aspect | Gemini 2.5 Flash | Groq LLaMA 3.3 70B |
|---|---|---|
| **Training Source** | Google proprietary data | Meta's open training mix |
| **Architecture** | Proprietary (likely MoE) | Dense transformer |
| **Strengths** | Long context, structured output | Speed, reasoning quality |
| **Failure Modes** | Occasionally over-extracts | Occasionally too conservative |
| **Combined Effect** | Gemini catches more, LLaMA filters false positives |

## Alternative Models Considered

| Model | Why Not Chosen |
|---|---|
| GPT-4o Mini | Requires paid credits; no free tier for new users |
| Claude 3.5 Sonnet | No free tier; higher output cost ($15/1M output) |
| Mistral Large | Smaller context (32K); less reliable structured output |
| DeepSeek V3 | Lower structured output quality; API availability issues |
| Groq Mixtral 8x7B | Smaller model; less accurate on technical extraction |

## Available Groq Models (Alternatives)

If rate limits are hit, these can be substituted:

| Model | Context | Speed | Use Case |
|---|---|---|---|
| `llama-3.3-70b-versatile` | 128K | Fast | **Default choice** |
| `llama-3.1-8b-instant` | 128K | Fastest | Quick iterations |
| `mixtral-8x7b-32768` | 32K | Fast | Fallback option |
| `gemma2-9b-it` | 8K | Fast | Simple tasks |