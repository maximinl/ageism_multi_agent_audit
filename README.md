# ageism_multi_agent_audit

A reproducible Python pipeline that runs a multi agent LLM analysis of interview or debate transcripts about age and work, then compares LLM output against a human qualitative researcher's coding.

## Research question

How do contemporary public discourses about older workers, retirement, and the labour market do *institutional work* (in the sense of Lawrence and Suddaby): do speakers maintain the early retirement paradigm, disrupt it, or some mixture? This pipeline lets a human qualitative coder triangulate their reading of a transcript with three frontier LLMs (Claude, GPT, Gemini), each used in two modes (inductive and framework guided) and replicated three times, for a total of 90 agent runs plus 3 meta synthesis runs per transcript.

## Design at a glance

```text
                     transcript
                         |
          +--------------+--------------+
          |              |              |
       Claude           GPT           Gemini
          |              |              |
   +------+------+ +-----+------+ +-----+------+
   | 5 inductive | | 5 inductive | | 5 inductive |
   | 5 framework | | 5 framework | | 5 framework |
   | x 3 repeats | | x 3 repeats | | x 3 repeats |
   +------+------+ +-----+------+ +-----+------+
          |              |              |
      meta x1         meta x1        meta x1
          |              |              |
          +--------------+--------------+
                         |
                  normalised DataFrame
                         |
            +------------+------------+
            |                         |
      passage matching          theme matrix
      (rapidfuzz, 85)           (5 dims + AI themes)
            |                         |
            +------------+------------+
                         |
              Cohen kappa (human vs each meta)
              Fleiss kappa (all 19 coders)
              passage by coder heatmap
              agreement bar chart
                         |
                    human (1)
            (qualitative researcher coding,
             schema in data/human_codes/)
```

Per transcript: 10 agents per model, 3 models, 3 repeats each, gives 90 agent runs. Plus one meta synthesis per model (3). Plus the human coder's file (1).

## Coding scheme (three levels)

The framework guided agents and the human coder share one institutional work coding scheme.

* Level 1: five dimensions (age specific competencies; attitudes towards change; body and mind; commitment and motivation; labour market and economic positioning).
* Level 2: form (Disrupting or Maintenance).
* Level 3: rhetorical mechanism (A1, A2 under Disrupting; B1 through B5 under Maintenance).

The full scheme text is held verbatim in `src/ageism_audit/prompts/coding_scheme.py` and is sent to agents without paraphrase.

## Documentation

For a write up suitable as the basis of a paper's methods section see
[`docs/methods.md`](docs/methods.md). Definitions of the technical terms used
in the methods document and in the codebase live in
[`docs/glossary.md`](docs/glossary.md). Both files are auto generated from the
code (the structured constants in `src/ageism_audit/prompts/coding_scheme.py`,
the agent specs in `prompts/inductive.py` and `prompts/framework.py`, and the
`RunConfig` in `src/ageism_audit/config.py`) by running `make docs`. Run
`make docs-check` in CI to fail loudly if the on disk docs drift from the code.

## Quick start

### 1. Install uv

See [astral.sh/uv](https://docs.astral.sh/uv/) for installation. On macOS:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Sync the environment

```bash
uv sync --extra dev
```

This creates `.venv/` and installs all dependencies pinned in `pyproject.toml`.

### 3. Add API keys

Copy `.env.example` to `.env` and fill in:

```bash
cp .env.example .env
```

Then edit `.env`:

```text
ANTHROPIC_API_KEY=sk_ant_...
OPENAI_API_KEY=sk_...
GOOGLE_API_KEY=...
```

`.env` is in `.gitignore`. Do not commit it.

#### OpenRouter mode (optional)

If you would rather run the panel through [OpenRouter](https://openrouter.ai) instead of the three direct vendor SDKs, add a single key and flip a switch:

```text
OPENROUTER_API_KEY=sk_or_...
AGEISM_AUDIT_USE_OPENROUTER=1
```

With `AGEISM_AUDIT_USE_OPENROUTER` set to `1`, `true`, or `yes`, `get_config()` returns the eight model OpenRouter panel defined in `src/ageism_audit/config.py` (`OPENROUTER_MODELS`): Claude Sonnet 4.5, Claude 3.5 Haiku, GPT-4o, Gemini 2.0 Flash, Gemini 2.5 Pro, DeepSeek V3, Llama 3.1 70B, Mistral Large. The three vendor keys are not consulted in this mode. Trade off: wider model variance and one key to manage, in exchange for OpenRouter's per token markup and one extra network hop per call.

### 4. Fetch the smoke test transcript

The smoke test uses the UK House of Commons Westminster Hall debate, "Raising the State Pension Age to 68", 1 February 2023. Hansard blocks scripted access, so retrieval is manual:

```bash
make fetch
```

Follow the printed instructions: open the URL, copy the full debate, paste into `data/transcripts/smoke_test_hansard_2023_02_01.txt`.

### 5. Run the smoke test

```bash
make smoke
```

This:

1. Verifies the transcript and all three API keys are present.
2. Prints a token cost estimate and asks for confirmation (y/n).
3. Runs all 93 LLM calls (90 agents + 3 metas), saving raw responses to `runs/<timestamp>/`.
4. Normalises results into a long form DataFrame.
5. Matches passages across coders.
6. Computes inter model agreement metrics, plus human vs model metrics if `data/human_codes/...json` has been filled in.
7. Renders three figures into `runs/<timestamp>/figures/`.
8. Prints a summary table.

### 6. Rerun analysis only (no API calls)

After the human coder fills in `data/human_codes/smoke_test_hansard_2023_02_01.json`:

```bash
make analyse
```

This reuses the latest `runs/<timestamp>/` outputs and recomputes all metrics.

## Outputs

```text
runs/<timestamp>/
  claude/
    inductive_1_thematic/{0,1,2}.json
    inductive_2_bias/{0,1,2}.json
    ...
    framework_5_labour_market/{0,1,2}.json
    meta.json
    manifest.json
  gpt/...
  gemini/...
  long_form.csv
  passages.csv
  agreement.json
  figures/
    passage_by_coder_heatmap.png
    agreement_per_model.png
    theme_matrix.png
    theme_matrix.csv
  summary.json
```

## Hansard licence note

The Westminster Hall transcript is published under the **Open Parliament Licence v3.0**, which permits reuse with attribution. See: [Open Parliament Licence](https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/). When citing, attribute to "UK Parliament, House of Commons Hansard, 1 February 2023, Westminster Hall debate on Raising the State Pension Age to 68."

## Limitations

* This pipeline runs against **one** transcript at a time. With one transcript, all kappa scores are **illustrative**, not psychometric. Real reliability work needs a corpus.
* Three LLM repeats per agent give a small variance estimate, not a sampling distribution.
* The framework is one (Lawrence and Suddaby flavoured) institutional work scheme. Other coding schemes will give other results.
* Passage matching uses `rapidfuzz` token set ratio at threshold 85. Quotes that paraphrase across coders will fail to match. Tighten or loosen as your corpus dictates.
* The current model identifiers (`claude opus 4 7`, `gpt 5`, `gemini 3 pro`) are placeholders for whatever the SDKs accept at run time. Adjust `src/ageism_audit/config.py` if the SDKs require a different exact identifier (for example with separators).
* The human coder produces one set of codes. Inter human reliability is not addressed here.

## Project layout

```text
ageism_multi_agent_audit/
  pyproject.toml
  README.md
  .env.example
  .gitignore
  Makefile
  data/
    transcripts/
      smoke_test_hansard_2023_02_01.txt
      smoke_test_hansard_2023_02_01.meta.json
    human_codes/
      smoke_test_hansard_2023_02_01.json
  src/ageism_audit/
    config.py
    io.py
    prompts/{inductive,framework,meta,coding_scheme}.py
    clients/{base,anthropic_client,openai_client,gemini_client}.py
    pipeline/{run_agents,run_meta,orchestrate}.py
    analysis/{normalise,passage_match,agreement,visualise}.py
  scripts/
    run_smoke_test.py
    fetch_smoke_transcript.py
  runs/
  tests/
```

## Licence

The code in this repository is MIT licensed. The Hansard transcript is **not** included in this repository and must be fetched manually under the Open Parliament Licence v3.0.
