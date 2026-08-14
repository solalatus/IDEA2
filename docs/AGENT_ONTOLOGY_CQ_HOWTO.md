# Agent Ontology competency-question extraction

## 1. What this mode does

Agent Ontology mode is IDEA2's lightweight, bottom-up/source-driven requirements elicitation profile:

```text
your real source files -> Agent Ontology IDEA2 -> candidate competency questions -> Agent Ontology YAML
```

It finds source-grounded knowledge requirements that may later complement the tacit and top-down requirements discovered in a domain-expert interview.

## 2. What it does not do

It does not build an ontology, store runtime answers, or prove that generated CQs are correct. The quick workflow does not require Notion or Hugging Face, does not ingest PDF/DOCX/PPTX directly, does not use RAG, and does not replace the later domain-expert interview.

## 3. Quick start (recommended)

Configure the LLM API key, then run:

```bash
python idea2/runner.py \
  --agent-ontology \
  --sources ./domain_docs/
```

`--agent-ontology` selects the Agent Ontology framing and a grounded temperature of `0.2`. `--sources` accepts one or more files or folders from anywhere; folders are searched recursively. Supported files are `.md`, `.txt`, `.xml`, and `.xsd`. Nothing is copied into `assets/`.

The run automatically creates both `assets/cqs/gNN_cqs.agent.yaml` and the latest-result alias `assets/cqs/agent_cqs.yaml`. These are **candidate Agent Ontology requirements**, not validated requirements.

## 4. Selecting source material

Choose real organizational material that records how work is performed, decisions and their inputs, rules, actions, responsibilities, exceptions, evidence, or verification. Useful categories include:

- SOPs and process descriptions: workflows, approvals, onboarding, incidents, procurement, or claims;
- policies and compliance material: approval, security, data-handling, quality, or compliance rules;
- work instructions and checklists: mandatory steps, preconditions, and completion checks;
- forms and templates: required information, outputs, approval fields, and decision inputs;
- role descriptions, RACI definitions, delegation rules, and approval responsibilities;
- contracts, agreements, and SLAs: obligations, thresholds, deadlines, exceptions, and remedies;
- operational knowledge bases, FAQs, training, and onboarding material;
- incident reports, audits, and postmortems: failure modes, controls, and exceptions;
- anonymized, legally appropriate curated real cases such as resolved tickets or reviewed decisions;
- data dictionaries, API specifications, XML/XSD schemas, reports, KPI definitions, and business definitions.

### Source selection checklist

```markdown
Processes / SOPs:
- [actual source]
Policies / constraints:
- [actual source]
Roles / responsibilities:
- [actual source]
Forms / required information:
- [actual source]
Operational knowledge:
- [actual source]
Exceptions / incidents / audits:
- [actual source]
Data definitions / schemas:
- [actual source]
Curated real cases, if appropriate:
- [actual source]
```

> More documents do not automatically produce better CQs.

Usually exclude or carefully curate marketing, press releases, general websites, unfiltered email/chat archives, duplicates, and unrelated documents. For every source ask whether it describes what the agent must understand; decisions and inputs; rules; allowed/required actions; exceptions; human involvement; evidence; or correctness/completion. If mostly not, omit it.

Unsupported PDF, DOCX, or PPTX material should first be converted externally to Markdown or plain text. Preserve headings, lists, numbering, readable tables, MUST/SHALL language, roles, exceptions, and input/output definitions. Remove OCR noise, repeated headers/footers, navigation, and duplicate pages.

IDEA2 passes the selected material into model context; it is not a retrieval system. Prefer a curated, coherent set over an entire company corpus. If it becomes too large, split it by process/domain, run separately, and combine and review the CQs downstream.

## 5. Optional agent scope

No scope is required. The built-in generic scope works when sources already match the intended domain. For a broader corpus, narrow the role inline:

```bash
python idea2/runner.py --agent-ontology --sources ./domain_docs/ \
  --agent-scope "AI agent supporting supplier qualification and approval"
```

Or use any UTF-8 text/Markdown file, located anywhere:

```bash
python idea2/runner.py --agent-ontology --sources ./domain_docs/ \
  --agent-scope-file /path/to/scope.md
```

A scope should state the future agent's role, responsibilities, boundaries, and supported decisions/actions. It should not predefine ontology classes, relationships, or CQ answers. The two scope options are mutually exclusive.

## 6. Output

```yaml
competency_questions:
  - id: cq_7e8d39f127ab
    text: Which conditions determine whether an action requires approval?
```

IDs are deterministic hashes of normalized text. Each item contains exactly `id` and `text`. A quick run produces a candidate CQ set for expert review. Adding `--save` also retains IDEA2's normal TXT/JSON-LD outputs.

## 7. What makes a good Agent Ontology CQ

- **Source grounded:** the source supports the requirement.
- **Agent relevant:** it materially helps the agent understand, decide, explain, verify, or act.
- **Atomic:** it expresses one requirement.
- **Conceptual:** it generalizes unnecessary named individuals, records, or cases.
- **Operationally meaningful:** it favors decision inputs, rules, actions, exceptions, evidence, verification, and human escalation over trivia.

## 8. What to do next

```text
agent_cqs.yaml -> Agent Ontology interviewer -> domain-expert review/refinement
               -> top-down CQ/action elicitation -> ontology construction
```

IDEA2 stops at the CQ handoff. The downstream interview confirms/refines source-derived candidates and adds tacit requirements.

## 9. Optional similarity filtering

Add `--similarity` to activate IDEA2's existing similarity analysis. This requires its Hugging Face model and authentication. It is off by default in Agent Ontology mode; legacy `--nosim` and `--nosimilarity` remain supported.

## 10. Optional advanced IDEA2 review

Notion is optional and used only with `--notion`:

```bash
python idea2/runner.py --agent-ontology --sources ./domain_docs/ --notion
```

Continue the existing expert-in-the-loop cycle with `python idea2/runner.py --find_rejected`, then:

```bash
python idea2/runner.py --agent-ontology --sources ./domain_docs/ \
  --reformulate --save --notion
```

Useful comments include “outside the target agent's role,” “descriptive but not operationally relevant,” “too specific to one case,” “combines two requirements,” and “not supported by the source.” Agent Ontology framing and scope are retained during reformulation.

## 11. Exporting accepted CQs

Advanced users can pull existing Notion-accepted CQs and create a deduplicated handoff:

```bash
python idea2/runner.py --agent-ontology --find_accepted
```

This preserves IDEA2's JSON output and also writes `assets/cqs/accepted_cqs.agent.yaml`.

## 12. Troubleshooting

- **No supported files:** check paths and use `.md`, `.txt`, `.xml`, or `.xsd`; convert PDF/DOCX externally.
- **Irrelevant, descriptive, instance-specific, or out-of-role CQs:** remove irrelevant sources or add a clearer `--agent-scope`.
- **Corpus too large:** split it into coherent process/domain groups.
- **Duplicates:** curate duplicate sources or optionally enable `--similarity`.
- **Old LLM history contaminates a run:** archive/delete the applicable `agent_ontology_*_history.json` file before starting a fresh Agent Ontology domain run. This mode keeps its Gemini/OpenAI histories separate from each other and from standard IDEA2 history.
- **Notion errors:** configure Notion only for advanced `--notion`, `--find_rejected`, or `--find_accepted` use.
- **Hugging Face authentication errors:** authenticate only when explicitly using `--similarity`, or omit that flag.
