# Glossary
Auto generated from code by `make docs`. Do not edit by hand: edit `src/ageism_audit/docgen.py` and rerun `make docs`. Definitions of the framework terms (Disrupting, Maintenance, Normalising, Valorising) are drawn from `src/ageism_audit/prompts/coding_scheme.py`. Definitions of method terms (kappa, passage match, meta analyst) include parameter values pulled from `config.py`. Cross references back to the methods document live at [methods.md](methods.md).

## Institutional work
<a id="institutional-work"></a>

Institutional work, in the sense developed by Lawrence and Suddaby (2006) and elaborated in subsequent organisation studies, refers to the purposive actions through which actors create, maintain, or disrupt social institutions. Applied to age and work, the term captures how speakers in public debate use language to entrench or to challenge taken for granted arrangements such as the early retirement paradigm, the assumed obsolescence of older workers, or the moral framing of intergenerational fairness. The codes in this pipeline (Levels 2 and 3) name specific moves that perform such work in discourse.

## Disrupting
<a id="disrupting"></a>

In the framework, *Disrupting* denotes rhetoric that challenges or dismantles the status quo (here, the early retirement paradigm). Operationally, a passage is coded Disrupting when the speaker challenges, undercuts, or repositions a settled assumption about older workers, retirement age, or the labour market. The two Disrupting mechanisms in the framework are *A1, disassociating moral foundations* (challenging the moral case for the status quo) and *A2, undermining assumptions and beliefs* (disputing taken for granted assumptions about older workers).

## Maintenance
<a id="maintenance"></a>

*Maintenance* denotes rhetoric that supports or defends the status quo. A passage is coded Maintenance when the speaker reinforces, defends, or restores an established arrangement: the existing pension age, the early retirement norm, the moral case against asking older workers to extend their careers, and so on. The five Maintenance mechanisms in the framework cover normalising, valorising, reinforcing moral foundations, restoration, and reversing.

## Normalising
<a id="normalising"></a>

*Normalising* (mechanism B1) is the maintenance move that reinforces a shared agreement supporting the status quo. Passages are normalising when the speaker treats some claim about older workers as already settled common sense and so does not need to argue for it. Rhetorically it often appears as appeals to what everyone knows, what is obvious, or what a reasonable person would agree with.

## Valorising
<a id="valorising"></a>

*Valorising* (mechanism B2) is the maintenance move that presents an exception that reinforces the rule (e.g. the unusually fit 60 year old). The classic example is the speaker who praises an unusually fit 60 year old as exceptional and in doing so confirms the implicit norm that most people of that age are not. Valorising passages are particularly interesting because surface level positivity about older workers can be working to maintain rather than to disrupt the underlying age order.

## Age image
<a id="age-image"></a>

Age image refers to a coherent picture, held by a speaker or circulating in a discourse, of what people of a given age are like: what they can and cannot do, what they value, what they are owed, and where they belong in the labour market. The framework's five Level 1 dimensions are designed so that an age image can be decomposed across competencies, attitudes towards change, body and mind, commitment and motivation, and labour market and economic positioning, rather than treated as a single global stereotype. Tracking which dimensions a speaker activates, and with what valence, is one way to compare speakers and parties.

## Deductive vs inductive coding
<a id="deductive-vs-inductive-coding"></a>

Deductive coding starts from a pre specified scheme (here, the three level institutional work framework) and applies it to the transcript: the analyst's task is to recognise instances of categories that already exist. Inductive coding starts from the transcript and lets categories emerge: the analyst's task is to name what is there. The pipeline runs both modes deliberately. Deductive (framework guided) agents test whether an LLM can apply a structured scheme reliably. Inductive agents test what the LLM would surface if it had no scheme. Convergence between the two is interpretable evidence that something in the transcript is salient regardless of the framing imposed by the prompt.

## Inter rater reliability
<a id="inter-rater-reliability"></a>

Inter rater reliability refers to the degree to which independent coders, applying the same scheme to the same material, arrive at the same codes. It is conventionally measured by chance corrected agreement coefficients such as Cohen's kappa for two raters and Fleiss kappa for more than two. In this pipeline the raters are the human qualitative coder, the three meta analysts, and (where needed) the latest agent runs across all three models, and the passages over which agreement is computed are the clusters produced by the passage matching step.

## Kappa
<a id="kappa"></a>

Kappa is a family of chance corrected agreement coefficients used to measure inter rater reliability on categorical scales. Cohen's kappa is defined for two raters as the observed agreement minus the agreement expected by chance, divided by one minus the agreement expected by chance: it equals 1 for perfect agreement, 0 for chance level agreement given the marginal distributions, and is negative when raters disagree more than chance would predict. Fleiss kappa generalises the construction to any number of raters scoring the same set of items, again on a categorical scale. Both are reported in this pipeline because they answer different questions: pairwise reliability between any two coders, and panel reliability across all coders.

## Passage match
<a id="passage-match"></a>

Passage match is the operation that decides whether two quotes, produced by two different coders, refer to the same underlying passage in the transcript. The pipeline uses the rapidfuzz `token_set_ratio` similarity score, which is robust to word order and to small lexical changes, with a threshold of 85 on a 0 to 100 scale. Quotes whose similarity to an existing cluster meets the threshold are added to that cluster; otherwise a new cluster is created. The cluster identifier (passage ID) is the unit over which agreement is then computed, so the choice of threshold is part of the method and must be reported with any agreement number.

## Meta analyst
<a id="meta-analyst"></a>

The meta analyst is a model call, run after all ten agents (in both modes) have each run three times for a given model. The meta analyst receives all 30 of that model's agent outputs together with the original transcript and produces one synthesis: which themes recur with high support, which passages are interpreted in incompatible ways across agents, where inductive and framework guided agents converge or diverge, and an overall reading of how the speaker discusses age and work. Each model produces its own meta analyst output. There are no cross model meta steps; comparison across models is done by the agreement metrics, not by another LLM call.

## Ground truth
<a id="ground-truth"></a>

Ground truth, in the context of this pipeline, refers to the set of codes produced by the human qualitative researcher, against which model output is compared. The phrase is used cautiously. There is no objectively correct coding of a political debate; the human coder's reading is itself a reading, shaped by training, theory, and time spent with the corpus. The human file is the best available reference standard for this study, but a fully rigorous design would include multiple human coders so that an inter human reliability baseline could be reported alongside the human vs model numbers. Until the human file is filled in, the AI vs human comparison is deferred and the pipeline reports only AI vs AI metrics.
