# Contributing to Orchnes 360

Thanks for helping! Please read the [code of conduct](CODE_OF_CONDUCT.md). Security issues go through [SECURITY.md](SECURITY.md), not public issues.

## Add a skill
1. Copy `templates/SKILL.template.md` to `skills/<your-skill>/SKILL.md`.
2. `name` must equal the folder name (lowercase, digits, hyphens, ≤ 64 chars).
3. `description` (≤ 1024 chars) must say **what** it does and **when** to use it, with phrases users actually type.
4. Keep `SKILL.md` lean (target < 200 lines). Put long material in `skills/<your-skill>/references/`
   and reference it by relative path.
5. Add eval scenarios in `evals/<your-skill>.md` (prompts + pass checks), and a scoped, explicit checker fixture in `evals/fixtures.json` following the [offline evaluator contract](evals/README.md).
6. Add the skill to the table in `README.md` and update `ROADMAP.md`.
7. Run `python scripts/validate.py`, `python scripts/evaluate_skills.py`, and `python -m unittest discover -s tests -v`. The first checks the repository-local skill format, not arbitrary YAML documents; use existing one-line strings (plain or simple quoted), and optional two-space-indented string metadata. Duplicate keys, symlinks, out-of-skill references and malformed/unsupported frontmatter are rejected.

## Quality bar
- Procedures end in a verifiable outcome.
- No vendor lock-in in the main `SKILL.md`; tool-specific setup goes in references.
- Test the skill on at least two realistic prompts and describe them in the PR.

## Pull requests
Small, focused PRs. One skill per PR when adding new skills.

## Maintainers: historical GitHub settings bootstrap

`scripts/github-setup.sh` is a historical administrative bootstrap, not a routine metadata or CI command. It can modify organization, GitHub Actions, security and branch settings. Repository transfers and profile repository/README creation require separate review; failed or ambiguous reads never authorize creation or transfer. A failed configuration creation attempt requires reconciliation before any retry. Never fetch and immediately execute the mutable remote script. Review the exact pinned source, verify the current organization policy and intended changes, and obtain explicit owner authorization before any separate administrative use. No invocation is needed to contribute skills or run local tests.

The unit tests use a fake in-process GitHub CLI with no authenticated provider or real mutation. They test error and read-back reporting, not successful live configuration.
