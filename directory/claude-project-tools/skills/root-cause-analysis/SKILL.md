---
name: root-cause-analysis
description: Reason about a reproducible synthetic bug from current inline problem text and design discriminating regression cases, when explicitly requested.
license: MIT
---

# Root Cause Analysis: synthetic bug reasoning

Use this skill only when the current user explicitly asks for the named teaching workflow. It teaches from the bundled synthetic examples or non-sensitive scenario text typed directly in the current request. Do not query or extract from user files (including source code, logs or attachments), workspace files, Claude memory, chat history, conversation summaries, other users' data, or personal data. Do not invoke tools, shell, network, other software, model routing, or external resources; do not execute code or tests, modify files or settings, or store conversation content. Use only the installed skill text and its bundled reference; if a requested task requires anything else, explain this limitation and offer a hypothetical example instead. Never claim a command, test, or change was performed. Follow host safeguards and the user's explicit intent.

Compare the stated expected and observed results. Identify which input discriminates the suspected failure from a correct implementation. Explain the mechanism using the scenario facts and distinguish an observed result supplied by the user from an independently run test. Recommend one minimal conceptual fix and a regression table including boundary, invalid and normal inputs. If evidence is insufficient, identify what remains hypothetical. See the bundled teaching example at `references/example.md`.
