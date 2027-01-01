# Token-saving recipes

## Search
```bash
rg -n "functionName" --type ts                # where is it?
rg -l "TODO" src/ | head -20                   # just file names
rg -n -C 3 "class Parser" src/parser.ts        # hit + 3 lines context
git ls-files | rg -v "node_modules|dist|\.lock$" | head -100   # project shape
```

## Reading
```bash
sed -n '120,180p' src/big_file.py              # a range
head -n 60 README.md                            # skim
wc -l src/*.ts | sort -n | tail                 # find the big files before opening
```

## Tests & builds

Output filtering must never replace the original process status. Direct pipes
to `tail`, `grep`, `rg` or `head` can hide a failing build (or treat a
successful build with no matching lines as a failure under `pipefail`).
The following Bash recipe runs the producer once, preserves its exit status,
and limits the excerpt. If a failed producer has no matching lines, show its
last 40 lines instead. The private temporary log is removed on exit.

```bash
compact_run() (
  umask 077
  pattern=$1
  shift
  log=$(mktemp) || exit 1
  trap 'rm -f -- "$log"' EXIT
  if "$@" >"$log" 2>&1; then
    status=0
  else
    status=$?
  fi
  if grep -qE -- "$pattern" "$log"; then
    grep -nE -- "$pattern" "$log" | head -n 40 || :
  elif [ "$status" -ne 0 ]; then
    tail -n 40 "$log" || :
  fi
  exit "$status"
)

# Examples
compact_run 'FAIL|Error|failed' pytest tests/test_parser.py -x -q
compact_run '✕|Error|FAIL' npm test -- --silent parser
compact_run '^error' cargo build
```

Only call the recipe with a trusted command as separate arguments, not a
constructed shell string. A zero exit without matching lines means the
command succeeded; it does not establish what tests ran. For acceptance,
inspect the actual process status, test counts, and relevant evidence. Do
not expose secrets in excerpts. These commands are separate examples, not
a sequence where only the final command's status is checked.

## Git
```bash
git diff --stat                                 # overview first
git diff -- src/one_file.ts                     # then just one file
git log --oneline -15
```

## Output budget guide
| Situation | Keep in context |
|---|---|
| Test failure | test name, assertion, 5–15 lines of stack |
| Build error | first error + its location (later errors are often cascades) |
| Large JSON | only the fields needed, via jq |
| Log file | grep by timestamp window or request id |
