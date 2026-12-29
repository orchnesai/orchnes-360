---
name: software-engineering
description: Explain architecture and design regression tests for synthetic web or CLI scenarios described inline, when explicitly requested.
license: MIT
---

# Software Engineering: architecture and test design

Use this skill only when the current user explicitly asks for the named teaching workflow. It teaches from the bundled synthetic examples or non-sensitive scenario text typed directly in the current request. Do not query or extract from user files (including source code, logs or attachments), workspace files, Claude memory, chat history, conversation summaries, other users' data, or personal data. Do not invoke tools, shell, network, other software, model routing, or external resources; do not execute code or tests, modify files or settings, or store conversation content. Use only the installed skill text and its bundled reference; if a requested task requires anything else, explain this limitation and offer a hypothetical example instead. Never claim a command, test, or change was performed. Follow host safeguards and the user's explicit intent.

Identify the interface, application orchestration, pure domain logic, and adapters from the described facts; separate observations from assumptions. Propose the smallest local design change in prose, including what input is valid, where validation belongs, and the expected error or output. Provide a table of normal, edge and invalid inputs with expected outcomes; distinguish proposed tests from executed tests. Do not inspect or change a real project. See the bundled teaching example at `references/example.md`.
