## Model list

All 55 model configurations in `models_used` (50 distinct by display name). Mean is the received composite score with genuine zero-scores included; *n/a* marks roster configurations that produced no parseable judgment in the frozen data (issued and received none). Judgments given counts the non-self judgments a model issued as judge, zero-scores included, so it can exceed the scored-judgment counts behind the judge-leniency means (e.g. Mistral Small Creative: 423 issued, 422 scored). Parameter counts are omitted: the repository records them only for the open ≤32B pool, not for the proprietary majority.

| Family | Model | Evals | Judgments given | Mean | Categories |
| --- | --- | ---: | ---: | ---: | --- |
| Ai2 | Olmo 3.1 32B Think | 10 | 13 | 4.99 | reas |
| Anthropic | Claude Opus 4.6 | 188 | 1632 | 8.43 | anly, code, comm, meta, reas |
| Anthropic | Claude Sonnet 4.6 | 188 | 1640 | 8.48 | anly, code, comm, meta, reas |
| Anthropic | Claude Opus 4.5 | 60 | 537 | 9.08 | anly, code, comm, edge, meta, reas |
| Anthropic | Claude Sonnet 4.5 | 60 | 538 | 9.07 | anly, code, comm, edge, meta, reas |
| Anthropic | Claude Sonnet 4.6 | 13 | 91 | 8.71 | mmax |
| ByteDance | Seed 1.6 Flash | 38 | 340 | 8.45 | comm |
| ByteDance | Seed 1.6 Flash | 10 | 89 | 9.43 | comm |
| DeepSeek | DeepSeek V3 | 188 | 1612 | 8.20 | anly, code, comm, meta, reas |
| DeepSeek | DeepSeek V3.2 | 60 | 530 | 9.03 | anly, code, comm, edge, meta, reas |
| Google | Gemini 3.1 Pro | 188 | 1612 | 6.44 | anly, code, comm, meta, reas |
| Google | Gemini 3 Flash Preview | 163 | 1434 | 8.74 | anly, code, edge, meta, reas |
| Google | Gemini 3 Pro Preview | 50 | 197 | 6.61 | anly, code, edge, meta, reas |
| Google | Gemini 2.5 Flash | 37 | 313 | 7.53 | reas |
| Google | Gemini 2.5 Flash | 30 | 270 | 8.93 | anly, comm, reas |
| Google | Gemma 3 27B | 14 | 124 | 8.83 | slm |
| Google | Gemini 3.1 Pro | 13 | 0 | n/a | mmax |
| Google | Gemini 2.5 Flash-Lite | 10 | 89 | 8.54 | comm |
| Google | Gemma 3n 4B | 1 | 7 | 1.84 | slm |
| IBM | Granite 4.0 Micro | 14 | 123 | 8.35 | slm |
| Meta | Llama 4 Scout | 14 | 123 | 8.45 | slm |
| Meta | Llama 3.1 8B | 13 | 117 | 7.58 | slm |
| Microsoft | Phi-4 14B | 13 | 117 | 8.92 | slm |
| MiniMax | MiniMax M2.5 | 163 | 1375 | 5.42 | anly, code, meta, mmax, reas |
| MiniMax | MiniMax M2 | 23 | 175 | 4.21 | code, mmax |
| MiniMax | MiniMax-01 | 13 | 91 | 7.99 | mmax |
| MiniMax | MiniMax M1 | 13 | 90 | 5.82 | mmax |
| MiniMax | MiniMax M2.1 | 13 | 88 | 3.51 | mmax |
| MiniMax | MiniMax M2.7 | 13 | 90 | 5.80 | mmax |
| Mistral | Mistral Small Creative | 48 | 423 | 9.03 | comm |
| Mistral | Devstral Small | 14 | 125 | 8.74 | slm |
| Mistral | Mistral Nemo 12B | 13 | 112 | 8.42 | slm |
| Moonshot | Kimi K2.5 | 14 | 26 | 4.94 | slm |
| NVIDIA | Nemotron 3 Super | 1 | 8 | 5.41 | slm |
| OpenAI | GPT-OSS-120B | 238 | 1842 | 8.13 | anly, code, comm, edge, meta, reas |
| OpenAI | GPT-5.4 | 188 | 1637 | 8.91 | anly, code, comm, meta, reas |
| OpenAI | GPT-5.2-Codex | 30 | 266 | 8.93 | code, edge, meta |
| OpenAI | GPT-5.4 | 13 | 91 | 9.11 | mmax |
| OpenAI | GPT-OSS-120B (Legal) | 10 | 63 | 9.34 | anly |
| Qwen/Alibaba | Qwen 3 32B | 25 | 191 | 5.33 | qwen, slm |
| Qwen/Alibaba | Qwen 3 8B | 25 | 201 | 9.15 | qwen, slm |
| Qwen/Alibaba | Qwen 3.5 122B-A10B | 11 | 69 | 7.69 | qwen |
| Qwen/Alibaba | Qwen 3.5 27B | 11 | 60 | 8.34 | qwen |
| Qwen/Alibaba | Qwen 3.5 35B-A3B | 11 | 42 | 7.71 | qwen |
| Qwen/Alibaba | Qwen 3.5 397B-A17B | 11 | 63 | 8.42 | qwen |
| Qwen/Alibaba | Qwen 3.5 9B | 11 | 32 | 5.66 | qwen |
| Qwen/Alibaba | Qwen 3 Coder Next | 11 | 76 | 8.50 | qwen |
| Qwen/Alibaba | Qwen 3 235B-A22B | 1 | 0 | n/a | qwen |
| Qwen/Alibaba | Qwen3-Next 80B-A3B | 1 | 0 | n/a | slm |
| Xiaomi | MiMo-V2-Flash | 228 | 1990 | 8.39 | anly, code, comm, edge, meta, reas |
| Zhipu | GLM 4.7 | 20 | 148 | 6.42 | code, comm |
| xAI | Grok 4.20 | 188 | 1626 | 8.63 | anly, code, comm, meta, reas |
| xAI | Grok 4.1 Fast | 40 | 359 | 9.20 | anly, comm, edge, meta |
| xAI | Grok 3 (Direct) | 40 | 359 | 8.91 | code, edge, meta, reas |
| xAI | Grok Code Fast 1 | 10 | 90 | 9.20 | code |
