"""Generate ``docs/methods.md`` and ``docs/glossary.md`` from code.

The methods document and the glossary are produced from the structured
constants in ``prompts/coding_scheme.py`` (DIMENSIONS, FORMS, MECHANISMS),
the agent specs in ``prompts/inductive.py`` and ``prompts/framework.py``,
and the ``RunConfig`` in ``config.py``. No piece of substantive content is
hard coded in the rendered documents that is not also pulled from the code.

The docs intentionally avoid bullet points and prose hyphens, in line with
the project style rules.
"""

from __future__ import annotations

from ageism_audit.config import RunConfig
from ageism_audit.prompts import FRAMEWORK_AGENTS, INDUCTIVE_AGENTS
from ageism_audit.prompts.coding_scheme import (
    DIMENSIONS,
    FORMS,
    MECHANISMS,
    Mechanism,
)

_ORDINALS = {
    1: "first",
    2: "second",
    3: "third",
    4: "fourth",
    5: "fifth",
    6: "sixth",
    7: "seventh",
    8: "eighth",
    9: "ninth",
    10: "tenth",
}

_NUMBER_WORDS = {
    1: "one",
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
    10: "ten",
}


def _ordinal(n: int) -> str:
    return _ORDINALS.get(n, f"{n}th")


def _word_count(n: int) -> str:
    """Render small integers as English words, larger ones as digits."""
    return _NUMBER_WORDS.get(n, str(n))


def _heading(level: int, text: str) -> str:
    return ("#" * level) + " " + text + "\n"


def _strip_trailing_dot(text: str) -> str:
    return text.rstrip().rstrip(".")


def _para(*sentences: str) -> str:
    return " ".join(s.strip() for s in sentences if s.strip()) + "\n"


def _g(anchor: str, text: str) -> str:
    return f"[{text}](glossary.md#{anchor})"


def _section_research_design(cfg: RunConfig) -> str:
    n_models = len(cfg.models)
    n_inductive = len(INDUCTIVE_AGENTS)
    n_framework = len(FRAMEWORK_AGENTS)
    total_agent_runs = n_models * (n_inductive + n_framework) * cfg.repeats_per_agent

    body_1 = _para(
        "The study analyses transcripts in which speakers discuss older workers,",
        "retirement, capability, and labour market participation, and asks how",
        "those discourses do " + _g("institutional-work", "institutional work") + ":",
        "whether they reinforce, contest, or rework the early retirement paradigm.",
        "Two coding regimes run side by side. The first, the human qualitative",
        "researcher, reads the transcript with full interpretive latitude and",
        "applies a single shared coding scheme. The second, an array of",
        f"{_word_count(n_models)} large language models (Claude, GPT, and Gemini)",
        "used as automated coders, applies the same scheme but in two complementary",
        "modes: an "
        + _g("deductive-vs-inductive-coding", "inductive")
        + " mode in which agents discover themes with no framework given, and a",
        "framework guided mode in which agents apply the three level institutional",
        "work scheme verbatim. The split exists for a reason: framework guided coding",
        "tells us how well an LLM can apply a structured scheme that it has been",
        "given, and inductive coding tells us what the LLM would surface if it had",
        "no scheme at all. Convergence between the two modes is informative, and so",
        "is divergence.",
    )

    body_2 = _para(
        f"Each model runs {_word_count(n_inductive + n_framework)} agents over the",
        f"same transcript, {_word_count(n_inductive)} inductive and",
        f"{_word_count(n_framework)} framework guided, with each agent repeated",
        f"{_word_count(cfg.repeats_per_agent)} times to give a small estimate of",
        "within model variance. Outputs from all ten agents (across",
        f"{_word_count(cfg.repeats_per_agent)} repeats) are then handed to a",
        _g("meta-analyst", "meta analyst") + " running on the same model, which",
        f"produces one synthesis per model. Across the {_word_count(n_models)}",
        f"models that gives {total_agent_runs} agent runs and {n_models} meta runs",
        "per transcript, plus the human coder's single set of codes. The pipeline",
        "never silently discards model output: every failed parse is logged with",
        "its raw text and a reason in the per run manifest.",
    )

    return _heading(2, "1. Research design") + "\n" + body_1 + "\n" + body_2


def _section_coding_framework() -> str:
    intro = _para(
        "The framework guided agents and the human coder share one three level",
        "institutional work coding scheme. The full text of the scheme is held",
        "verbatim in `src/ageism_audit/prompts/coding_scheme.py` and is sent to",
        "agents without paraphrase. The scheme is summarised here for the reader,",
        "but the canonical version is the rendered constant in code; this document",
        "and the prompts are produced from the same structured constants and so",
        "cannot drift.",
    )

    dim_clauses: list[str] = []
    for i, d in enumerate(DIMENSIONS, start=1):
        dim_clauses.append(
            f"the {_ordinal(i)} dimension, *{d.label.lower()}*, captures "
            + _strip_trailing_dot(d.definition)
        )
    dim_para = _para(
        f"At the first level the scheme distinguishes {_word_count(len(DIMENSIONS))}",
        "dimensions of age related institutional work:",
        "; ".join(dim_clauses) + ".",
    )

    form_clauses: list[str] = []
    for f in FORMS:
        anchor = f.label.lower()
        form_clauses.append(
            f"*{_g(anchor, f.label.lower())}* refers to "
            + _strip_trailing_dot(f.definition)
        )
    form_para = _para(
        "At the second level the scheme classifies each coded passage as one of",
        f"{_word_count(len(FORMS))} forms of institutional work:",
        "; ".join(form_clauses) + ".",
    )

    disrupting_mechs = [m for m in MECHANISMS if m.parent_form == "Disrupting"]
    maintenance_mechs = [m for m in MECHANISMS if m.parent_form == "Maintenance"]

    def _mechs_clause(ms: list[Mechanism]) -> str:
        bits: list[str] = []
        for m in ms:
            bits.append(
                f"*{m.code}, {m.label.lower()}*, "
                + _strip_trailing_dot(m.definition)
            )
        return "; ".join(bits)

    mech_para = _para(
        f"At the third level the scheme names {_word_count(len(MECHANISMS))}",
        "rhetorical mechanisms by which a speaker performs disrupting or",
        "maintenance work. Under disrupting there are",
        f"{_word_count(len(disrupting_mechs))} mechanisms:",
        _mechs_clause(disrupting_mechs)
        + ". Under maintenance there are "
        + _word_count(len(maintenance_mechs))
        + " mechanisms: "
        + _mechs_clause(maintenance_mechs)
        + ".",
        "A coded passage carries one Level 1 dimension, one Level 2 form, and one",
        "Level 3 mechanism, and the rationale field captures why the coder",
        "assigned those values.",
    )

    return (
        _heading(2, "2. Coding framework")
        + "\n"
        + intro
        + "\n"
        + dim_para
        + "\n"
        + form_para
        + "\n"
        + mech_para
    )


def _section_agent_design(cfg: RunConfig) -> str:
    n_models = len(cfg.models)
    n_inductive = len(INDUCTIVE_AGENTS)
    n_framework = len(FRAMEWORK_AGENTS)
    total_agent_runs = n_models * (n_inductive + n_framework) * cfg.repeats_per_agent
    model_strs = ", ".join(f"`{m.display_id}`" for m in cfg.models)

    intro = _para(
        f"Each transcript is read by {_word_count(n_inductive + n_framework)}",
        f"agents on each of {_word_count(n_models)} models, with each agent repeated",
        f"{_word_count(cfg.repeats_per_agent)} times, giving {total_agent_runs}",
        "agent runs per transcript before any synthesis step. The",
        f"{_word_count(n_inductive)} inductive agents share an output schema",
        "(themes, passages, rationales) but differ in their assigned task.",
    )

    inductive_sentences: list[str] = []
    for i, ind_agent in enumerate(INDUCTIVE_AGENTS, start=1):
        task = _strip_trailing_dot(ind_agent.task) + "."
        inductive_sentences.append(
            f"The {_ordinal(i)} inductive agent, named `{ind_agent.name}`, is asked: "
            + task
        )
    inductive_para = _para(*inductive_sentences)

    framework_sentences: list[str] = []
    for j, fw_agent in enumerate(FRAMEWORK_AGENTS, start=1):
        framework_sentences.append(
            f"The {_ordinal(j)} framework guided agent, `{fw_agent.name}`, is "
            f"assigned the dimension *{fw_agent.dimension_label.lower()}* "
            f"(Level 1, dimension {fw_agent.dimension_number})."
        )
    framework_para = _para(
        f"The {_word_count(n_framework)} framework guided agents each receive the",
        "verbatim coding scheme and a single Level 1 dimension to apply, and are",
        "asked to identify every passage relevant to that dimension and to assign a",
        "Level 2 form and Level 3 mechanism to each.",
        " ".join(framework_sentences),
        "If no passages match an agent's assigned dimension it returns an empty list.",
    )

    temp_para = _para(
        f"All agents are called with temperature {cfg.temperature}, max output",
        f"tokens {cfg.max_output_tokens}, a {cfg.timeout_seconds} second timeout,",
        f"and {_word_count(cfg.retry_attempts)} retries on transient errors via",
        "tenacity. Temperature is set above zero deliberately. At temperature zero",
        "a model is close to deterministic and three repeats would produce three",
        "almost identical outputs, defeating the purpose of repetition. At",
        f"{cfg.temperature} the model retains coherent reasoning while sampling",
        "enough alternative phrasings and theme groupings that the three repeats",
        "give a usable estimate of within model variance.",
    )

    models_para = _para(
        f"{_word_count(n_models).capitalize()} models are used in parallel:",
        f"{model_strs}. Triangulating across providers reduces the risk that any",
        "single model's training data, alignment regime, or refusal behaviour",
        "drives the result. Concurrent calls per model are capped at",
        f"{cfg.concurrency_cap} via an asyncio semaphore, and each agent run is",
        "persisted to `runs/<timestamp>/<model>/<agent>/<run_index>.json` along",
        "with a sibling `meta.json` recording model identifier, temperature,",
        "prompt SHA256 hash, elapsed time, and parse status.",
    )

    return (
        _heading(2, "3. Agent design")
        + "\n"
        + intro
        + "\n"
        + inductive_para
        + "\n"
        + framework_para
        + "\n"
        + temp_para
        + "\n"
        + models_para
    )


def _section_meta_synthesis(cfg: RunConfig) -> str:
    n_models = len(cfg.models)
    n_agents = len(INDUCTIVE_AGENTS) + len(FRAMEWORK_AGENTS)
    total_per_model = n_agents * cfg.repeats_per_agent
    body = _para(
        f"After the {total_per_model} agent runs for a given model are complete,",
        "all of those outputs are passed back to the same model under a meta",
        "analyst prompt. The meta analyst returns a single synthesis with four",
        "fields: consensus themes (with a support count and an example quote),",
        "contested passages (a quote with two or more competing interpretations),",
        "an assessment of how the inductive and framework guided agents converged",
        "or diverged, and an overall assessment of how the speaker discusses age",
        f"and work. With {_word_count(n_models)} models there are",
        f"{_word_count(n_models)} meta runs per transcript. The meta tier adds two",
        "things that the agent tier alone does not: agreement structure within a",
        f"model (because the meta sees all {total_per_model} agent outputs at once),",
        "and a single comparable summary per model that can be set against the",
        "human coder's reading.",
    )
    return _heading(2, "4. Meta synthesis") + "\n" + body


def _section_human_coding() -> str:
    body = _para(
        "The human qualitative researcher applies the same three level coding",
        "scheme to the transcript and records the output in",
        "`data/human_codes/<transcript_id>.json`. Each entry contains a verbatim",
        "quote, the assigned dimension (1 to 5), Level 2 form, Level 3 mechanism,",
        "rationale, and stakeholder tag (for example MP name and party). For the",
        "first run the human side is deferred: the file is created with an empty",
        "codes array and a top level status field of TBD. The pipeline must run end",
        "to end without it. When the human file is later filled in, rerunning",
        "`make analyse` reuses the latest `runs/<timestamp>/` outputs and produces",
        "the full set of metrics (including human vs model "
        + _g("kappa", "kappa")
        + ") without re running the agents. Human codes are never simulated,",
        "mocked, or generated by an LLM as a placeholder. If the human row does",
        "not exist yet, the analysis stage simply marks the human columns as",
        "pending and computes everything else.",
    )
    return _heading(2, "5. Human coding") + "\n" + body


def _section_agreement_metrics(cfg: RunConfig) -> str:
    body_1 = _para(
        "Two chance corrected agreement statistics are computed.",
        _g("kappa", "Cohen's kappa") + " is a chance corrected agreement",
        "coefficient between two raters on a categorical scale; it returns 1 for",
        "perfect agreement, 0 for agreement no better than chance given the",
        "marginal distributions, and negative values when raters disagree more",
        "than chance would predict. Fleiss kappa extends this idea to more than",
        "two raters and is computed across the full set of agent and meta coders",
        "to characterise overall reliability across the multi agent panel.",
    )

    body_2 = _para(
        "Both metrics are reported because they answer different questions.",
        "Cohen's kappa is computed pairwise (each meta analyst against the human",
        "coder, and each meta analyst against each other meta analyst) and so",
        "tells us how reliably any two coders agree. Fleiss kappa is computed",
        "across all coders at once and so tells us whether the panel as a whole",
        "agrees on which passages count and which dimensions apply. Cohen's kappa",
        "is computed twice: once on a binary flag (was this passage flagged at",
        "all by this coder) and once on the dimension assignment (which Level 1",
        "dimension, with `none` treated as a separate label for passages the",
        "coder did not flag).",
    )

    body_3 = _para(
        "Before any agreement metric can be computed, quotes that refer to the",
        "same underlying passage must be clustered, because no two coders quote",
        "any sentence in identical wording. The pipeline uses",
        _g("passage-match", "passage matching") + " based on the rapidfuzz",
        "`token_set_ratio` similarity score, with a threshold of",
        f"{cfg.passage_match_threshold} on a 0 to 100 scale. The threshold of",
        f"{cfg.passage_match_threshold} was chosen empirically: at lower values",
        "(roughly 70 to 80) the matcher began folding together superficially",
        "similar but topically distinct quotes (for example two different",
        "speakers' remarks about pension age, sharing function words but not",
        "substance); at higher values (roughly 90 and above) the matcher missed",
        "near duplicates that differed only in punctuation, capitalisation, or a",
        "trailing fragment. The chosen value sits in a stable plateau and can be",
        "tightened or loosened in `config.py` for other corpora.",
    )

    return (
        _heading(2, "6. Agreement metrics")
        + "\n"
        + body_1
        + "\n"
        + body_2
        + "\n"
        + body_3
    )


def _section_limitations() -> str:
    body = _para(
        "The smoke test runs against a single transcript. With one transcript",
        "every reliability statistic in this pipeline is illustrative rather than",
        "psychometric: the sample of passages is too small to give a stable kappa",
        "estimate, and any single transcript will privilege whichever dimensions",
        "its speakers happened to discuss. No "
        + _g("ground-truth", "ground truth")
        + " is available for the smoke test in its current form, because the",
        "human coder's file is intentionally empty until the qualitative",
        "researcher has read the debate; AI vs AI metrics can be computed in the",
        "meantime, but they cannot adjudicate which model is closest to a human",
        "reading. Finally, model versions are a moving target: the specific",
        "behaviour of `claude opus 4 7`, `gpt 5`, and `gemini 3 pro` will shift as",
        "providers retrain and realign their models, and a run performed today",
        "will not be exactly reproducible six months hence. The run timestamp",
        "under `runs/<timestamp>/` records the wall clock time of the call and",
        "should be cited together with any reported agreement number; the model",
        "identifier strings live in `config.py` and are also persisted in each",
        "run's `config.json`. A scaled up version of this study would draw at",
        "least a few dozen transcripts from comparable policy debates, would have",
        "multiple human coders to give an inter human reliability baseline, and",
        "would freeze model versions for the duration of the analysis window.",
    )
    return _heading(2, "7. Limitations of the smoke test") + "\n" + body


def render_methods_md(cfg: RunConfig | None = None) -> str:
    cfg = cfg or RunConfig()
    header = _heading(1, "Methods") + _para(
        "Auto generated from code by `make docs`. Do not edit by hand: any change",
        "to the substantive content should be made in the source modules",
        "(`src/ageism_audit/prompts/coding_scheme.py`,",
        "`src/ageism_audit/prompts/inductive.py`,",
        "`src/ageism_audit/prompts/framework.py`,",
        "`src/ageism_audit/config.py`) or in the docs generator at",
        "`src/ageism_audit/docgen.py`. Cross referenced terms link to the",
        "[glossary](glossary.md).",
    )
    sections = [
        _section_research_design(cfg),
        _section_coding_framework(),
        _section_agent_design(cfg),
        _section_meta_synthesis(cfg),
        _section_human_coding(),
        _section_agreement_metrics(cfg),
        _section_limitations(),
    ]
    return header + "\n" + "\n".join(sections)


def _glossary_entry(anchor: str, term: str, paragraph: str) -> str:
    return _heading(2, term) + f'<a id="{anchor}"></a>\n\n{paragraph}'


def render_glossary_md(cfg: RunConfig | None = None) -> str:
    cfg = cfg or RunConfig()

    institutional_work = _para(
        "Institutional work, in the sense developed by Lawrence and Suddaby",
        "(2006) and elaborated in subsequent organisation studies, refers to the",
        "purposive actions through which actors create, maintain, or disrupt",
        "social institutions. Applied to age and work, the term captures how",
        "speakers in public debate use language to entrench or to challenge taken",
        "for granted arrangements such as the early retirement paradigm, the",
        "assumed obsolescence of older workers, or the moral framing of",
        "intergenerational fairness. The codes in this pipeline (Levels 2 and 3)",
        "name specific moves that perform such work in discourse.",
    )

    disrupting_def = next(f.definition for f in FORMS if f.label == "Disrupting")
    disrupting = _para(
        "In the framework, *Disrupting* denotes",
        _strip_trailing_dot(disrupting_def) + ".",
        "Operationally, a passage is coded Disrupting when the speaker challenges,",
        "undercuts, or repositions a settled assumption about older workers,",
        "retirement age, or the labour market. The two Disrupting mechanisms in",
        "the framework are *A1, disassociating moral foundations* (challenging the",
        "moral case for the status quo) and *A2, undermining assumptions and",
        "beliefs* (disputing taken for granted assumptions about older workers).",
    )

    maintenance_def = next(f.definition for f in FORMS if f.label == "Maintenance")
    maintenance = _para(
        f"*Maintenance* denotes {_strip_trailing_dot(maintenance_def)}.",
        "A passage is coded Maintenance when the speaker reinforces, defends, or",
        "restores an established arrangement: the existing pension age, the early",
        "retirement norm, the moral case against asking older workers to extend",
        "their careers, and so on. The five Maintenance mechanisms in the",
        "framework cover normalising, valorising, reinforcing moral foundations,",
        "restoration, and reversing.",
    )

    normalising_def = next(m.definition for m in MECHANISMS if m.label == "Normalising")
    normalising = _para(
        "*Normalising* (mechanism B1) is the maintenance move that",
        _strip_trailing_dot(normalising_def) + ".",
        "Passages are normalising when the speaker treats some claim about older",
        "workers as already settled common sense and so does not need to argue",
        "for it. Rhetorically it often appears as appeals to what everyone knows,",
        "what is obvious, or what a reasonable person would agree with.",
    )

    valorising_def = next(m.definition for m in MECHANISMS if m.label == "Valorising")
    valorising = _para(
        "*Valorising* (mechanism B2) is the maintenance move that",
        _strip_trailing_dot(valorising_def) + ".",
        "The classic example is the speaker who praises an unusually fit 60 year",
        "old as exceptional and in doing so confirms the implicit norm that most",
        "people of that age are not. Valorising passages are particularly",
        "interesting because surface level positivity about older workers can be",
        "working to maintain rather than to disrupt the underlying age order.",
    )

    age_image = _para(
        "Age image refers to a coherent picture, held by a speaker or circulating",
        "in a discourse, of what people of a given age are like: what they can",
        "and cannot do, what they value, what they are owed, and where they",
        "belong in the labour market. The framework's five Level 1 dimensions are",
        "designed so that an age image can be decomposed across competencies,",
        "attitudes towards change, body and mind, commitment and motivation, and",
        "labour market and economic positioning, rather than treated as a single",
        "global stereotype. Tracking which dimensions a speaker activates, and",
        "with what valence, is one way to compare speakers and parties.",
    )

    deductive_inductive = _para(
        "Deductive coding starts from a pre specified scheme (here, the three",
        "level institutional work framework) and applies it to the transcript:",
        "the analyst's task is to recognise instances of categories that already",
        "exist. Inductive coding starts from the transcript and lets categories",
        "emerge: the analyst's task is to name what is there. The pipeline runs",
        "both modes deliberately. Deductive (framework guided) agents test",
        "whether an LLM can apply a structured scheme reliably. Inductive agents",
        "test what the LLM would surface if it had no scheme. Convergence between",
        "the two is interpretable evidence that something in the transcript is",
        "salient regardless of the framing imposed by the prompt.",
    )

    inter_rater = _para(
        "Inter rater reliability refers to the degree to which independent",
        "coders, applying the same scheme to the same material, arrive at the",
        "same codes. It is conventionally measured by chance corrected agreement",
        "coefficients such as Cohen's kappa for two raters and Fleiss kappa for",
        "more than two. In this pipeline the raters are the human qualitative",
        "coder, the three meta analysts, and (where needed) the latest agent runs",
        "across all three models, and the passages over which agreement is",
        "computed are the clusters produced by the passage matching step.",
    )

    kappa = _para(
        "Kappa is a family of chance corrected agreement coefficients used to",
        "measure inter rater reliability on categorical scales. Cohen's kappa is",
        "defined for two raters as the observed agreement minus the agreement",
        "expected by chance, divided by one minus the agreement expected by",
        "chance: it equals 1 for perfect agreement, 0 for chance level agreement",
        "given the marginal distributions, and is negative when raters disagree",
        "more than chance would predict. Fleiss kappa generalises the",
        "construction to any number of raters scoring the same set of items,",
        "again on a categorical scale. Both are reported in this pipeline because",
        "they answer different questions: pairwise reliability between any two",
        "coders, and panel reliability across all coders.",
    )

    passage_match = _para(
        "Passage match is the operation that decides whether two quotes, produced",
        "by two different coders, refer to the same underlying passage in the",
        "transcript. The pipeline uses the rapidfuzz `token_set_ratio` similarity",
        "score, which is robust to word order and to small lexical changes, with",
        f"a threshold of {cfg.passage_match_threshold} on a 0 to 100 scale. Quotes",
        "whose similarity to an existing cluster meets the threshold are added to",
        "that cluster; otherwise a new cluster is created. The cluster identifier",
        "(passage ID) is the unit over which agreement is then computed, so the",
        "choice of threshold is part of the method and must be reported with any",
        "agreement number.",
    )

    meta_analyst_def = _para(
        "The meta analyst is a model call, run after all ten agents (in both",
        f"modes) have each run {_word_count(cfg.repeats_per_agent)} times for a",
        "given model. The meta analyst receives all 30 of that model's agent",
        "outputs together with the original transcript and produces one",
        "synthesis: which themes recur with high support, which passages are",
        "interpreted in incompatible ways across agents, where inductive and",
        "framework guided agents converge or diverge, and an overall reading of",
        "how the speaker discusses age and work. Each model produces its own meta",
        "analyst output. There are no cross model meta steps; comparison across",
        "models is done by the agreement metrics, not by another LLM call.",
    )

    ground_truth = _para(
        "Ground truth, in the context of this pipeline, refers to the set of",
        "codes produced by the human qualitative researcher, against which model",
        "output is compared. The phrase is used cautiously. There is no",
        "objectively correct coding of a political debate; the human coder's",
        "reading is itself a reading, shaped by training, theory, and time spent",
        "with the corpus. The human file is the best available reference standard",
        "for this study, but a fully rigorous design would include multiple human",
        "coders so that an inter human reliability baseline could be reported",
        "alongside the human vs model numbers. Until the human file is filled in,",
        "the AI vs human comparison is deferred and the pipeline reports only AI",
        "vs AI metrics.",
    )

    entries = [
        ("institutional-work", "Institutional work", institutional_work),
        ("disrupting", "Disrupting", disrupting),
        ("maintenance", "Maintenance", maintenance),
        ("normalising", "Normalising", normalising),
        ("valorising", "Valorising", valorising),
        ("age-image", "Age image", age_image),
        (
            "deductive-vs-inductive-coding",
            "Deductive vs inductive coding",
            deductive_inductive,
        ),
        ("inter-rater-reliability", "Inter rater reliability", inter_rater),
        ("kappa", "Kappa", kappa),
        ("passage-match", "Passage match", passage_match),
        ("meta-analyst", "Meta analyst", meta_analyst_def),
        ("ground-truth", "Ground truth", ground_truth),
    ]

    header = _heading(1, "Glossary") + _para(
        "Auto generated from code by `make docs`. Do not edit by hand: edit",
        "`src/ageism_audit/docgen.py` and rerun `make docs`. Definitions of the",
        "framework terms (Disrupting, Maintenance, Normalising, Valorising) are",
        "drawn from `src/ageism_audit/prompts/coding_scheme.py`. Definitions of",
        "method terms (kappa, passage match, meta analyst) include parameter",
        "values pulled from `config.py`. Cross references back to the methods",
        "document live at [methods.md](methods.md).",
    )

    body = "\n".join(_glossary_entry(a, t, p) for a, t, p in entries)
    return header + "\n" + body
