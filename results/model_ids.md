## Model identifiers

Exact model identifiers for the registry keys in `model_list.md`, taken from the frozen data. *API model string* and *routing* are read from `model_metadata.json`; *call dates* are the first and last peer-matrix evaluation timestamps in which the key appears. Keys whose identifier was not recorded in the frozen data are listed separately below and are *not* reconstructed.

| Registry key | API model string | Routing | Call dates |
| --- | --- | --- | --- |
| `claude_opus_46` | `anthropic/claude-opus-4.6` | openrouter | 2026-04-01 to 2026-04-03 |
| `claude_sonnet_46` | `anthropic/claude-sonnet-4.6` | openrouter | 2026-04-01 to 2026-04-03 |
| `deepseek_v4` | `deepseek/deepseek-chat-v3-0324` | openrouter | 2026-04-01 to 2026-04-03 |
| `devstral` | `mistralai/devstral-small` | openrouter | 2026-03-15 to 2026-04-03 |
| `gemini_25_flash` | `google/gemini-2.5-flash` | openrouter | 2026-04-02 to 2026-04-03 |
| `gemini_31_pro` | `google/gemini-3.1-pro-preview` | openrouter | 2026-04-01 to 2026-04-03 |
| `gemini_3_flash` | `google/gemini-3-flash-preview` | openrouter | 2026-02-07 to 2026-04-03 |
| `gemma3_27b` | `google/gemma-3-27b-it` | openrouter | 2026-03-15 to 2026-04-03 |
| `gemma_3n_4b` | `google/gemma-3n-e4b-it` | openrouter | 2026-04-03 |
| `gpt_5_4` | `openai/gpt-5.4` | openrouter | 2026-04-01 to 2026-04-03 |
| `gpt_oss_120b` | `openai/gpt-oss-120b` | openrouter | 2026-02-07 to 2026-04-03 |
| `granite_40` | `ibm-granite/granite-4.0-h-micro` | openrouter | 2026-03-15 to 2026-04-03 |
| `grok_420` | `x-ai/grok-4.20` | openrouter | 2026-04-01 to 2026-04-03 |
| `kimi_k25` | `moonshotai/kimi-k2.5` | openrouter | 2026-03-15 to 2026-04-03 |
| `llama4_scout` | `meta-llama/llama-4-scout` | openrouter | 2026-03-15 to 2026-04-03 |
| `mimo_v2_flash` | `xiaomi/mimo-v2-flash` | openrouter | 2026-02-07 to 2026-04-03 |
| `minimax_m25` | `minimax/minimax-m2.5` | openrouter | 2026-03-18 to 2026-04-03 |
| `mistral_small_creative` | `mistralai/mistral-small-creative` | openrouter | 2026-02-07 to 2026-04-03 |
| `nemotron_3_super` | `nvidia/nemotron-3-super-120b-a12b:free` | openrouter | 2026-04-03 |
| `qwen3_32b` | `qwen/qwen3-32b` | openrouter | 2026-03-15 to 2026-04-03 |
| `qwen3_8b` | `qwen/qwen3-8b` | openrouter | 2026-03-15 to 2026-04-03 |
| `qwen3_next_80b` | `qwen/qwen3-next-80b-a3b-instruct:free` | openrouter | 2026-04-03 |
| `seed_16_flash` | `bytedance-seed/seed-1.6-flash` | openrouter | 2026-04-02 to 2026-04-03 |

**Identifiers not recorded in the frozen data (32 of 55 registry keys).** The per-evaluation `model_metadata.json` file was added to the pipeline partway through the campaign and is present in 186 of 286 peer-matrix evaluations. For the following keys no API model string is recorded anywhere in the frozen dataset, and we do not reconstruct one; only the display name and call dates are known:

- `claude_opus` (Claude Opus 4.5) — 2026-02-07
- `claude_sonnet` (Claude Sonnet 4.5) — 2026-02-07
- `deepseek_v3` (DeepSeek V3.2) — 2026-02-07
- `gemini_2_5_flash` (Gemini 2.5 Flash) — 2026-02-07
- `gemini_2_5_flash_lite` (Gemini 2.5 Flash-Lite) — 2026-02-07
- `gemini_3_pro` (Gemini 3 Pro Preview) — 2026-02-07
- `glm_4_7` (GLM 4.7) — 2026-02-07
- `gpt_codex` (GPT-5.2-Codex) — 2026-02-07
- `gpt_oss_legal` (GPT-OSS-120B (Legal)) — 2026-02-07
- `grok_4_1_fast` (Grok 4.1 Fast) — 2026-02-07
- `grok_code_fast` (Grok Code Fast 1) — 2026-02-07
- `grok_direct` (Grok 3 (Direct)) — 2026-02-07
- `judge_claude_sonnet` (Claude Sonnet 4.6) — 2026-03-18
- `judge_gemini` (Gemini 3.1 Pro) — 2026-03-18
- `judge_gpt54` (GPT-5.4) — 2026-03-18
- `llama31_8b` (Llama 3.1 8B) — 2026-03-15
- `minimax_01` (MiniMax-01) — 2026-03-18
- `minimax_m1` (MiniMax M1) — 2026-03-18
- `minimax_m2` (MiniMax M2) — 2026-02-07 to 2026-03-18
- `minimax_m21` (MiniMax M2.1) — 2026-03-18
- `minimax_m27` (MiniMax M2.7) — 2026-03-18
- `mistral_nemo` (Mistral Nemo 12B) — 2026-03-15
- `olmo_think` (Olmo 3.1 32B Think) — 2026-02-07
- `phi4` (Phi-4 14B) — 2026-03-15
- `qwen35_122b_a10b` (Qwen 3.5 122B-A10B) — 2026-03-17
- `qwen35_27b` (Qwen 3.5 27B) — 2026-03-17
- `qwen35_35b_a3b` (Qwen 3.5 35B-A3B) — 2026-03-17
- `qwen35_397b_a17b` (Qwen 3.5 397B-A17B) — 2026-03-17
- `qwen35_9b` (Qwen 3.5 9B) — 2026-03-17
- `qwen3_235b_a22b` (Qwen 3 235B-A22B) — 2026-03-17
- `qwen3_coder_next` (Qwen 3 Coder Next) — 2026-03-17
- `seed_1_6_flash` (Seed 1.6 Flash) — 2026-02-07
