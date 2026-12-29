# Changelog

All notable changes to Orchnes 360 are documented here. Versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.3.1] — 2026-12-29
### Added
- Root Agent Plugins v1 metadata; local GitHub Copilot CLI 1.0.129 installation and Microsoft Vally 0.20.0 lint verified for all 26 skills.
- Native Google Antigravity manifest and 460×460 ORCHNES logo; local CLI 1.6.5 installation verified for all 26 skills, strict staged validation with no findings.
- Free static Hugging Face Skill Explorer linking to the public skill source and generating local CLI commands.
- Host-specific installation evidence in `docs/COMPATIBILITY.md`. No hosted marketplace acceptance or model workflow is claimed.
### Changed
- Repository moved to the `orchnesai` organization: links, badges and install commands now use `github.com/orchnesai/...` (old `github.com/orchnes/...` links redirect).
### Fixed
- `scripts/github-setup.sh` now prints GitHub's error message when a step fails, stops early if the `gh` token lacks the `admin:org` scope, reuses the organization's existing default code security configuration, and no longer reports a configuration as "created" when the API call failed.

## [0.3.0] — 2026-11-22
### Added
- Project renamed to **Orchnes 360**; Claude Code plugin and marketplace name `orchnes-360`.
- Verified compatibility matrix for OpenAI Codex, Claude Code, Claude.ai, Cursor, GitHub Copilot, Gemini CLI, Windsurf, Cline, Aider, Continue, ChatGPT and plain LLM APIs (`docs/COMPATIBILITY.md`).
- Turkish README (`README.tr.md`).
- Community files: code of conduct, security policy, issue and pull request templates.
### Changed
- Install section rewritten with officially documented paths (`.agents/skills/` covers Codex, Cursor, Copilot, Gemini CLI, Windsurf).
- Validator enforces Agent Skills spec frontmatter fields (mirrors the official `skills-ref` rules) and requires an eval file and README row per skill.

## [0.2.0] — 2026-11-22
### Added
- Skills: `analysis`, `daily-assistant`, `diagrams-mapping`, `growth-operations`, `market-research`, `brand-ip`, `company-setup`, `commerce-integrations`, `product-build`, `ai-integration`, `infrastructure-planning`, `security-operations`, `visual-design`, `content-social`, `workflow-automation`, `research`, `agent-orchestra`, `guided-discovery`, `memory`, `agent-behavior`.
- Eval scenarios for all 26 skills with recorded results (`evals/`, `evals/results/`).

## [0.1.0] — 2026-11-21
### Added
- First skills: `autonomous-loop`, `planner`, `token-economy`, `software-engineering`, `root-cause-analysis`, `codebase-analysis`.
- Claude Code plugin manifest, validator script and CI workflow.
