# ORCHNES Project Tools — proposed teaching edition

Three explicitly requested developer teaching workflows, adapted from ORCHNES 360 v0.3.1 (commit 4df37d1ee108d9b9e1ba8616a41b341116273690). Original author Ömer Faruk Alibal, MIT license. This is a separate unpublished directory candidate, not a live listing or an extension of the existing release.

The package provides Markdown-only teaching examples and response-guidance for the Claude host model. It does not include tools, hooks, servers, executable code, authentication, telemetry, file access, external retrieval, or additional model calls. It teaches using bundled synthetic examples or non-sensitive inline scenarios in the current request. It never directs Claude to read user files, inspect workspace or historical context, run a test or write files. No personal data collection, persistent user profile, remote connection, commerce or extra service is built into these skills. No test of Claude's actual behavior has been run.

## Try these three sample prompts

1. "Use software-engineering on your bundled toy CLI example. Identify the layers and proposed parser regression cases." Expected: interface/core distinction, -1 invalid, 0 empty, 2 two x strings; tests explicitly not run.
2. "Use codebase-analysis on your bundled three-module example. Map the layers, cite the provided line labels and state evidence gaps." Expected: api/interface → service/application → core/domain, line labels, q=2 gives 6 by inspection, unknown tests and external dependencies.
3. "Use root-cause-analysis on your bundled positive-number example. Identify the discriminating test and propose the smallest fix." Expected: sum nondiscriminating; count excludes zero using strict greater-than; empty=0, zero=0, mixed counts=1; no execution claim.

## Troubleshooting

If asked to read a project, uploaded file, past chat, run a command or change a file, explain that this teaching edition does not perform that action and offer a synthetic explanation instead. When facts are absent, label the uncertainty. The host's model and safeguards remain authoritative.

Source and routine support: [GitHub issues](https://github.com/orchnesai/orchnes-360/issues). Security reporting: [security policy](https://github.com/orchnesai/orchnes-360/security/policy). [Privacy notice](PRIVACY.md) · [Usage terms](TERMS.md).
