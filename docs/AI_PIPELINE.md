# When AI integrates (and when it does not)

## Stage map

```text
✅ DONE     Schema + seed knowledge + PubMed/OpenAlex watch + read API
→ NOW       Swappable local AI (discover + research) + Google checker → Atlas queue
  LATER     Editorial acceptance into knowledge@x.y.z
  LATER     Web/mobile clients
```

AI feeds **Human Atlas knowledge** through a gated pipeline. Apps come later.

## Canonical AI flow

```text
1) DISCOVER   local model (swappable)  — find/rank new information
2) RESEARCH   local model (swappable)  — gruntwork extract/reason on chosen sources
3) GOOGLE     Gemini API (Workspace)   — live check / confirm claims
4) ATLAS      pipelines/queue + drafts — humans promote into knowledge/
```

**Local models never publish. Google never publishes. Humans accept into `knowledge/`.**

Swap models anytime: [MODEL_SWAP_AND_GOOGLE_CHECK.md](MODEL_SWAP_AND_GOOGLE_CHECK.md)

| Stage | Who | Swappable? |
|-------|-----|------------|
| Discover | Ollama / vLLM / any OpenAI-compatible | Yes (`models.yaml` / CLI) |
| Research | Same endpoint family, often a larger model | Yes |
| Google check | Gemini via AI Studio or Vertex (Workspace org) | Model choice yes; provider stays Google |
| Atlas publish | Human PR | — |

## Hardware

- **3× RTX 3090** on Windows: default **Ollama + Open WebUI**
- Optional later: WSL2 + vLLM for max batch throughput

See [pipelines/hybrid/README.md](../pipelines/hybrid/README.md).
