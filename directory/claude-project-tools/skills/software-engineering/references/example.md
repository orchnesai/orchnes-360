# Bundled example: toy CLI

Synthetic scenario: the interface parses a `count` integer argument, then calls a pure core function that returns a list containing "x" repeated count times. Requirement: negative counts are invalid; zero is valid.

Expected reasoning:
- CLI interface handles argument parsing, error messages and exit status; core handles repeat behavior and may enforce the domain invariant.
- Reject -1 explicitly (error and nonzero exit), accept 0 (empty list), accept 2 (two x strings).
- Suggested regression cases are -1, 0 and 2; do not claim results were executed.
- The scenario has no real repository, external integration or payment.

Use this as a static design exercise only. 
