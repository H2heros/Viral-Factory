# Local creative planner (Ollama)

The creative planner uses a local Ollama HTTP service. No hosted LLM API key or paid AI endpoint is required; the model runs on the machine where Ollama is installed.

## Install

1. Install Ollama from https://ollama.com.
2. Pull the default model:

```bash
ollama pull qwen2.5:7b
```

3. Start Ollama:

```bash
ollama serve
```

4. Start Viral Factory with the default local URL, or configure:

```bash
export VIRAL_FACTORY_PLANNER_URL=http://127.0.0.1:11434
export VIRAL_FACTORY_PLANNER_MODEL=qwen2.5:7b
```

The studio's "Optimiser avec l'IA créative locale" action asks the local model for an enhanced English video prompt and a concise 2–6 shot storyboard. The user can edit the resulting prompt before submitting a video job.

The planner is optional. If Ollama is not running, ordinary text-to-video job submission remains available. CPU inference is possible but may be slow; running the planner and LongCat video model on the same GPU can cause VRAM contention. Use CPU or a separate machine for the planner if needed.
