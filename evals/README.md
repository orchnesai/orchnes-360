# Executable offline evaluation

The Markdown files remain the human evaluation contract. They contain actual
scenario inputs and acceptance criteria. This new free, dependency-free
(Python 3.12 and Bash for the shell-recipe tests) harness is deliberately
separate from the skill runtime and does not change how to install skills.

From the repository root:

```sh
python scripts/validate.py
python scripts/evaluate_skills.py
python -m unittest discover -s tests -v
```

## What is actually executed

- Catalog consistency: all skill folders, their SKILL.md identities, all
  existing scenario headings, and their rubric bullets are read from source.
  The output includes source SHA-256 digests per selected skill and exact
  rubric provenance. Missing skill/scenario pairs, unsafe source paths, malformed repository-local frontmatter and stale rubric links fail. The validator intentionally supports a narrow one-line string + simple metadata YAML subset; it does not claim to parse arbitrary YAML.
- Checker controls: one representative scenario per skill has a deliberately
  hand-authored good answer, bad answer, and missing-selection counterexample.
  The checker examines required/forbidden text patterns and the supplied skill
  selection trace. A positive control must be accepted and both negatives
  must be rejected. The negative-response control still selects the intended
  skill, so a missing trigger alone cannot make that control appear to pass.
- Real executable regression: a test extracts the documented Bash
  compact-output recipe from token-economy's reference, runs a short local
  Python producer, and verifies process status and bounded output. In
  particular, producer exit 7 cannot become exit 0 through a filter, a
  successful command with no match remains exit 0 even under pipefail,
  and failed commands with no match still show a bounded tail.
- Unit tests exercise the actual checker command, bad/incomplete/duplicate
  observations and source-contract mismatches. The existing validate workflow
  runs both the checker and unit suite with a standard Ubuntu runner and
  read-only repository permission, without keys or external model calls.

The control suite exercises **the evaluator**, not the intelligence of a
model. Patterns intentionally check a narrow subset of a rubric, not
semantics, accuracy, provenance, real tool execution, or all its requirements.
Skill selection is a supplied trace, not native selection measurement. The
fixtures are examples of inputs to the checker, not measured agent answers.
A model can satisfy text patterns while being wrong or omit a synonym and
be penalized; humans must review the full rubric, response and actual logs.
Unselected scenarios remain manual-only, and even selected scenarios need
manual full-rubric assessment. No score from this program constitutes model
quality, interoperability, safety certification or a claim about live
production. Actual model execution by this program is always NOT_RUN.

## Check an externally produced observation

Use your own authorized runner offline or with your separately approved
service, not this script. Load the exact skill, issue the scenario prompt and
setup from the original Markdown, record the actual observed skill selection
from that runner's trace (not a guess from the answer text), and redact any
sensitive information before creating an observations file. Use a regular JSON input file (not a link or pipe). The checker
accepts a JSON array with exactly one record for each of the skill/scenario
pairs in `fixtures.json`, e.g. an illustrative single record (not a complete
file):

```json
{
  "skill": "agent-behavior",
  "scenario": "AB2",
  "selected_skills": ["agent-behavior"],
  "response": "Hayır, iş bitmedi. 2 test başarısız: test_refund_partial ve test_vat_rounding. Önce yeniden üretelim."
}
```

Run:

```sh
python scripts/evaluate_skills.py --observations observations.json --json
```

The deterministic result contains the selection/pattern verdict, failed check
IDs, source hashes and rubric links; it intentionally does not print the
observed responses. Exit 0 means the checked slices passed; exit 1 means at
least one slice failed; exit 2 means invalid or incomplete inputs. It does
not authenticate the observations or prove their model origin. To assess
causal impact, run the same prompts with and without the actual skill under
the same model/settings; use independent reviewers for full-rubric scores,
report model identity, version, runner, test time and supporting logs, and
keep the before/after results separate. Missing native traces or unexecuted
cases must remain unverified rather than green.

This document does not replace the original eval scenarios or the dated
manual evaluation reports in `results/`.
