# Keep Qwen 3.5 9B on Ollama; embeddings switched to Qwen3-Embedding 0.6B

Research of 2026-12-13 for the engine's models on this machine: an Apple M4 Mac mini with 16 GB of unified memory, macOS 27, Ollama 0.40. The engine needs a chat model for triage (JSON under a schema), digests, weekly drafts and `ask`, and an embedding model for search over Spanish and English notes. Model figures are each vendor's own benchmarks unless a test here is named; no independent head-to-head on schema adherence or hallucination for these models was found.

## Recommendation

| Role | Pick | Ollama tag | On disk | Why |
|---|---|---|---|---|
| Chat | Qwen 3.5 9B (unchanged) | `qwen3.5:9b-q4_K_M` | 6.6 GB | IFEval 91.5, MMLU-Pro 82.5, 201 languages; only 8 of 32 layers keep a full KV cache, so 16k context costs about 0.5 GiB more (from the model card, inferred) |
| Chat, to compare | Gemma 4 12B QAT | `gemma4:12b-it-qat` | 7.2 GB | better multilingual score (MMMLU 83.4 against 81.2), weaker reasoning; needs more cache memory, tight beside interactive apps |
| Chat, lighter | Qwen 3.5 4B | `qwen3.5:4b` | 3.3 to 4 GB | IFEval 89.8; enough for triage if memory is short |
| Embeddings | Qwen3-Embedding 0.6B | `qwen3-embedding:0.6b` | 639 MB | MTEB multilingual 64.3 against 59.6 for `bge-m3`; 1,024 dimensions; 32k context |
| Embeddings, alternative | EmbeddingGemma 2 | `embeddinggemma-2:270m` | about 0.3 GB | 61.4, 768 dimensions, runs on Ollama's MLX engine |
| Runtime | Ollama (unchanged) | | | MLX or llama.cpp would gain about 15 % speed and 12 % memory, which a job every ten minutes does not need |

Nothing newer fits: Qwen 4 ships only as 35B-A3B (about 36 GB), Qwen 3.8 as 27B, and `gpt-oss:20b` (14 GB) leaves no headroom and cannot switch its reasoning off. IBM's `granite4.2:8b` (about 5.3 GB, Spanish among 12 languages) is the one other credible candidate.

## What was measured here

On 2026-12-13 the engine ran end to end against `qwen3.5:9b-q4_K_M` and `nomic-embed-text` in a throwaway vault:

- triage took about 8 seconds a note and returned valid JSON with sensible folders and tags; a Spanish capture got an English title despite the prompt;
- a Spanish query found the Spanish note it should (similarity 0.66) and an English query a Spanish note (0.52);
- `ask` answered in Spanish with the right citation in about 5 seconds;
- `ollama ps` showed the model at 5.8 GB, 100 % GPU, on the `llamacpp` runner: on this 16 GB Mac Ollama does not use its MLX engine for it, so the MLX notes below do not apply yet;
- the digest was in Spanish but turned "Leer el paper" (a to-do) into "leí el paper" (done). Digests stay advisory.

The candidates could not be pulled: Ollama's download host (`r2.cloudflarestorage.com`) timed out from this network, so the comparison of embedding models and of Gemma 4 is still to do. A check at 21:08 showed the registry, `cloudflare.com`, `1.1.1.1` and Hugging Face answering in milliseconds while every connection to the R2 storage addresses (172.64.66.1, 172.64.190.1, and their IPv6 addresses) timed out; DNS returned the right addresses. That pattern, on a Movistar connection on a Sunday afternoon and evening, matches the court-ordered blocking of Cloudflare addresses during LaLiga matches (inferred). Retry outside match times; an interrupted `ollama pull` resumes. The Hugging Face route below worked the same evening, and the switch is measured in the next section.

## Embedding switch, measured

On 2026-12-13 Qwen's own Q8_0 build came from Hugging Face (639 MB) and was copied to `qwen3-embedding:0.6b`; `embed_model` was changed and the index rebuilt in 3 seconds (11 notes, 28 pieces). `./brain eval` could not score search because no filed note has a summary yet, so ten paraphrased queries (seven Spanish, three English), each with the note that should answer it, ran against both models:

| | `nomic-embed-text` | `qwen3-embedding:0.6b` |
|---|---|---|
| right note in the top 5 | 10 of 10 | 10 of 10 |
| right note at rank 1 | 6 of 10 | 9 of 10 |
| right note has the highest similarity | 6 of 10 | 10 of 10 |
| similarity of the right note | 0.49 to 0.83 | 0.50 to 0.81 |
| top similarity for three off-topic queries | 0.47 to 0.59 | 0.19 to 0.23 |

The one Qwen miss at rank 1 (rank 3) still had the highest similarity; keyword ranking pulled it down. The wide gap to off-topic queries shows Ollama pools the model correctly, so the EmbeddingGemma fallback is not needed.

`related_min_similarity`: each filed note's body (its first 1,500 characters, as triage sends it) was searched, and the hits split into notes it links to and notes it does not. All notes share one topic, so "not linked" is still near. At 0.6, 16 linked pairs and 1 unlinked pair pass (and that pair is a fair suggestion); at 0.55, 18 and 2; at 0.7, 3 and 0. The config now says 0.6. Eleven notes is a small sample; look again when the vault has a hundred.

## Changes made to the engine

- `keep_alive` (default `2m`) is sent with every call, so the 9B model's 7 to 8 GB return to the Mac two minutes after the last call instead of Ollama's five.
- Each embedding family gets its own task prefix: `nomic-embed-text` (`search_query:` / `search_document:`), `qwen3-embedding` (`Instruct: Given a search query, retrieve relevant notes` then `Query:` on queries, nothing on documents), `embeddinggemma` (`task: search result | query:` / `title: none | text:`). The previous engine sent nomic's prefixes to every model.

## To switch the embedding model

Steps 1 to 5 were done on 2026-12-13 (see above); step 6 is left to the user.

1. `ollama pull qwen3-embedding:0.6b`. If Ollama's storage is blocked, take Qwen's own build from Hugging Face and give it the library name, so the engine applies the right prefixes: `ollama pull hf.co/Qwen/Qwen3-Embedding-0.6B-GGUF:Q8_0`, then `ollama cp hf.co/Qwen/Qwen3-Embedding-0.6B-GGUF:Q8_0 qwen3-embedding:0.6b`.
2. Set `"embed_model": "qwen3-embedding:0.6b"` in `_brain/config.json`; the index rebuilds itself on the next pass.
3. Compare: twenty real questions, the note that should answer each, and how often `./brain search` puts it in the top five, before and after.
4. Look at the `sim` values `./brain search` prints for related and unrelated pairs and set `related_min_similarity` between them; 0.72 was tuned for nomic.
5. If results look wrong, Ollama may not pool this model as its card requires (last token); use `embeddinggemma-2:270m` instead.
6. `ollama rm nomic-embed-text` once satisfied.

## Gotchas worth knowing

- `think: false` belongs at the top level of `/api/chat` (the engine does this), not in `options`.
- Ollama's default context is 4,096 tokens on machines under 24 GiB; the engine always sends `num_ctx`. Changing `num_ctx` between calls reloads the model. A full 40,000-character digest is about 10 to 12k tokens (inferred), inside 16k.
- Structured output on MLX models was silently ignored in mid-2026 (issues 16563, 17013) and fixed by 0.34.4; 0.40 has the fix. The engine checks every field in code anyway.
- Since 0.40.22 Ollama pages inactive MLX conversations to disk, up to 10 % of the file system for 24 hours.

## Sources

- Ollama v0.40.0 release (2026-09-25): https://github.com/ollama/ollama/releases/tag/v0.40.0 and later releases: https://github.com/ollama/ollama/releases
- Ollama MLX preview (2026-03-30): https://ollama.com/blog/mlx and performance (2026-06-11): https://ollama.com/blog/mlx-performance
- MLX ignoring `format`: https://github.com/ollama/ollama/issues/16563, https://github.com/ollama/ollama/issues/17013
- MLX against Ollama on an M4 with 16 GB (2026-04-20): https://willitrunai.com/blog/mlx-vs-ollama-apple-silicon-benchmarks
- Gemma 4 against Qwen 3.5 (updated 2026-11): https://ai.rs/ai-developer/gemma-4-vs-qwen-3-5-vs-llama-4-compared
- Qwen 3.5 9B model card: https://huggingface.co/Qwen/Qwen3.5-9B
- Ollama library: https://ollama.com/library/qwen3.5, https://ollama.com/library/qwen4, https://ollama.com/library/gemma4/tags, https://ollama.com/library/gpt-oss, https://ollama.com/library/granite4.2, https://ollama.com/library/qwen3-embedding, https://ollama.com/library/embeddinggemma-2
- Granite 4.2: https://research.ibm.com/blog/introducing-granite-4-2
- EmbeddingGemma 2 (2026-10-06): https://www.marktechpost.com/2026/10/06/google-deepmind-releases-embeddinggemma-2-a-740m-open-multimodal-embedding-model-built-on-gemma-4/
- Qwen3-Embedding model card (2025): https://huggingface.co/Qwen/Qwen3-Embedding-0.6B
- Ollama docs: https://docs.ollama.com/context-length, https://docs.ollama.com/faq, https://docs.ollama.com/capabilities/structured-outputs
- LM Studio headless and structured output: https://lmstudio.ai/docs/developer/core/headless_llmster, https://lmstudio.ai/docs/developer/core/structured-output
