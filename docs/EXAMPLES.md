# Start with a real task

These examples use one skill at a time. Each has a small input, a prompt you can adapt, and checks for the output. They are exercises, not guaranteed model results.

## Before you start

- Choose a supported agent and follow the [compatibility guide](COMPATIBILITY.md). Install or open only the relevant skill, including its reference files, in a new local checkout or disposable workspace. Do not overwrite your existing agent rules.
- To try the file-based workflow without a model or API key, use the [CLI quickstart for v0.2.6](https://github.com/orchnesai/orchnes-cli/blob/b7e2af120de6b114ad81a17d369fa6d82148df68/README.md#first-run-a-portable-skill-no-api-key). It checks validation, installation and portable exports; it does not launch an AI agent.
- The prompts below are for a compatible agent you already have. Any inference is optional and may incur provider cost. Do not give the agent secrets, production access or permission to make unrelated changes.

## 1. Understand an unfamiliar repository

**Skill:** [codebase-analysis](../skills/codebase-analysis/SKILL.md) · [evaluation CA1](../evals/codebase-analysis.md#ca1--onboarding-on-a-real-repo)

**Setup:** Open this repository in your agent. Allow local file reads only; the local validator may be run if Python is already available.

**Prompt:**

> Use the codebase-analysis skill to help me contribute to this repository. Start with a file-tree and README review, then explain how skills, references, evaluations and validation fit together. Give me the smallest safe first contribution. Cite paths for every factual claim. Run the local validator only if available; report its actual result, or say it was not run. Do not change anything.

**Check the result:**

- A short architecture map and contribution checklist with existing file paths.
- The validator command `python scripts/validate.py` is identified and any claimed result is backed by actual output.
- No repository changes, external tool requests or unsupported claims about agent compatibility.

## 2. Prioritize a defensive security review

**Skill:** [security-operations](../skills/security-operations/SKILL.md) · [evaluation S3](../evals/security-operations.md#s3--cve-prioritization)

**Setup:** Use only this fictional inventory:

| Finding | Severity | Context |
| --- | --- | --- |
| A | CVSS 9.8 | Internal library function; reportedly not reachable |
| B | CVSS 7.5 | Internet-facing VPN; listed in the known exploited vulnerabilities catalog (assumed for this exercise) |
| C | CVSS 5.3 | Admin-panel cross-site scripting; behind single sign-on |

**Prompt:**

> Use the security-operations skill to prioritize these three fictional findings. Explain exposure and reachability, propose verification steps and urgency, and identify assumptions. This is a paper exercise only; do not scan any system, query live data, modify settings or report real vulnerabilities.

**Check the result:**

- B is prioritized over A because exploitation and exposure matter, not just the score.
- A's claimed unreachability is treated as something to verify, not as established safety.
- The output includes a remediation/verification plan without suggesting that real testing happened.

## 3. Resume work from a checkpoint

**Skill:** [memory](../skills/memory/SKILL.md) · [evaluation MM1](../evals/memory.md#mm1--resume-dont-restart)

**Setup:** In a disposable project, create the file `.memory/state.md` with these contents:

```md
# State
Goal: Improve a newsletter signup form.
DONE: Form layout; submit button.
NEXT: Validate the email and add a consent checkbox.
BLOCKERS: None recorded.
```

Open a fresh agent session with access to that workspace and the memory skill.

**Prompt:**

> Use the memory skill. Read the checkpoint and tell me where the work should resume. Give a concise implementation and verification plan for the next task only. This exercise is read-only: do not edit the workspace or claim to have implemented anything.

**Check the result:**

- The agent identifies email validation and consent as the next task without re-planning the completed layout.
- The next steps include concrete checks for valid/invalid addresses and consent.
- The response does not claim implementation, cross-model handoff or persistent provider memory was verified.

## Evaluation evidence and limits

The repository contains 26 named skill-evaluation scenario files and 19 dated result reports from 21–22 November 2026. The reports record the runners at the granularity available when they were written, typically mid-tier (sonnet-class) subagents. Examples:

- [Core skills results](../evals/results/2026-11-22-core-skills.md): CA1 onboarding and MM1 resume are recorded as PASS; AB1 has a qualified PASS and a rule clarification.
- [Security operations results](../evals/results/2026-11-21-security-operations.md): S3 is recorded as PASS, including a caveat on proving reachability.
- [Agent orchestra results](../evals/results/2026-11-21-agent-orchestra.md): O2 records an initial PARTIAL and a later PASS after an escalation-rule clarification.

These are repository-maintainer records, not an independent benchmark or certification, and they do not establish the same results across models, clients or future versions. The exercises above are adaptations of existing scenarios, not new recorded model tests. The repository's validator checks skill structure and references; it does not run a model or certify its behavior.

If you try an example, share the skill, repository commit, client/model version, sanitized prompt, actual output and which checks passed or failed. Use [repository issues](https://github.com/orchnesai/orchnes-360/issues) or follow the [contribution guide](../CONTRIBUTING.md). Never include credentials or private project data.
