---
name: codebase-analysis
description: Explain component boundaries and evidence in a synthetic source sketch supplied as inline scenario text, when explicitly requested.
license: MIT
---

# Codebase Analysis: read-only teaching

Use this skill only when the current user explicitly asks for the named teaching workflow. It teaches from the bundled synthetic examples or non-sensitive scenario text typed directly in the current request. Do not query or extract from user files (including source code, logs or attachments), workspace files, Claude memory, chat history, conversation summaries, other users' data, or personal data. Do not invoke tools, shell, network, other software, model routing, or external resources; do not execute code or tests, modify files or settings, or store conversation content. Use only the installed skill text and its bundled reference; if a requested task requires anything else, explain this limitation and offer a hypothetical example instead. Never claim a command, test, or change was performed. Follow host safeguards and the user's explicit intent.

Map the components actually present in the described synthetic sketch: interface, application and domain responsibilities, dependency arrows, and a short call flow. Cite the inline scenario's named lines or supplied identifiers; when evidence is missing label it unknown. Discuss only code quality and test gaps visible in that scenario. Do not infer missing modules, live dependencies, data access, vulnerabilities, runtime results, or full-repository coverage. See the bundled teaching example at `references/example.md`.
