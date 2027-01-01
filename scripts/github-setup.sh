#!/usr/bin/env bash
# Orchnes 360 — GitHub settings as code for the "orchnesai" organization and its repositories.
#
# Historical organization bootstrap; this mutates organization and repository settings.
# Do not run as a routine metadata refresh. Review current policies, ownership and
# release/security settings before any explicitly approved administrative execution.
# What it does:
#   1. Organization profile, member defaults, Actions policy, code security defaults
#   2. Organization profile README (orchnesai/.github -> profile/README.md)
#   3. Moves orchnes/orchnes-360 and orchnes/orchnes-cli into orchnesai (old links redirect)
#   4. Repository settings: features, merge rules, security, Actions, "Protect main" ruleset, topics
#
# Run on your own computer, signed in as the account that owns the organization:
#   1. Install GitHub CLI: https://cli.github.com
#   2. gh auth login              (choose the "orchnes" account)
#   3. gh auth refresh -s admin:org   (lets the script change organization settings)
#   4. bash github-setup.sh
set -euo pipefail

ORG=orchnesai
OLD_OWNER=orchnes
REPOS=(orchnes-360 orchnes-cli)

command -v gh >/dev/null || { echo "GitHub CLI (gh) is not installed: https://cli.github.com"; exit 1; }
login=$(gh api user --jq .login)
if ! role=$(gh api "orgs/$ORG/memberships/$login" --jq .role 2>/dev/null); then
  echo "Unable to verify organization owner role; no changes made." >&2
  exit 1
fi
[ "$role" = "admin" ] || { echo "'$login' is not an owner of $ORG. Run: gh auth login (choose the owner account)"; exit 1; }
scopes=$(gh api -i user 2>/dev/null | tr -d '\r' | sed -n 's/^[Xx]-[Oo][Aa]uth-[Ss]copes: //p')
# Classic/OAuth tokens list their scopes; fine-grained tokens send none, so only check when present.
case ", $scopes," in
  ", ,"|*", admin:org,"*) ;;
  *) echo "The gh token lacks the admin:org scope (has: $scopes). Run: gh auth refresh -h github.com -s admin:org"; exit 1 ;;
esac

failures=0
ok()   { echo "  ✔ $1"; }
warn() { echo "  ⚠ $1"; }
# On failure, show GitHub's own error message so the cause is visible (missing scope, plan, typo...).
fail() { failures=$((failures + 1)); warn "$1 (failed — review before retrying)"; [ -n "$2" ] && printf '%s\n' "$2" | grep -E '"message"|^gh:' | sed 's/^/      /' || true; }
put()  { local err; err=$(gh api --method PUT "$1" 2>&1 >/dev/null) && ok "$2" || fail "$2" "$err"; }
json() { local body err; body=$(cat); err=$(gh api --method "$1" "$2" --input - <<<"$body" 2>&1 >/dev/null) && ok "$3" || fail "$3" "$err"; }

# ---------------------------------------------------------------- 1. organization
echo "== organization $ORG"
json PATCH "orgs/$ORG" "profile and member defaults (members: read-only, no repo creation/forking)" <<EOF
{"name": "Orchnes 360",
 "description": "Open-source Agent Skills and Rust CLI for reusable AI workflows.",
 "blog": "https://orchnes.com",
 "default_repository_permission": "read",
 "members_can_create_repositories": false,
 "members_can_create_public_repositories": false,
 "members_can_create_private_repositories": false,
 "members_can_create_pages": false,
 "members_can_fork_private_repositories": false,
 "web_commit_signoff_required": false}
EOF

json PUT "orgs/$ORG/actions/permissions" "Actions: all repos, only allowed actions" \
  <<<'{"enabled_repositories": "all", "allowed_actions": "selected"}'
json PUT "orgs/$ORG/actions/permissions/selected-actions" "Actions: GitHub-owned + verified + dtolnay/rust-toolchain" \
  <<<'{"github_owned_allowed": true, "verified_allowed": true, "patterns_allowed": ["dtolnay/rust-toolchain@*"]}'
json PUT "orgs/$ORG/actions/permissions/workflow" "Workflow token: read-only, cannot approve PRs" \
  <<<'{"default_workflow_permissions": "read", "can_approve_pull_request_reviews": false}'

# Code security defaults for every repo (current and new). CodeQL "default setup" is left alone on
# purpose: each repo runs its own CodeQL workflow, and default setup would conflict with it.
CFG_NAME="Orchnes secure defaults"
is_id() { [[ "$1" =~ ^[0-9]+$ ]]; }
# Reuse the organization's current default configuration if there is one (for example one made in
# the web UI); otherwise look for ours by name; otherwise create it.
if ! cfg_id=$(gh api "orgs/$ORG/code-security/configurations/defaults" \
           --jq '[.[] | select(.configuration.target_type=="organization") | .configuration.id][0] // empty' 2>/dev/null); then
  fail "read code security default configuration; do not guess" ""
  cfg_id=""
elif is_id "$cfg_id"; then
  ok "code security: reusing the organization's default configuration (id $cfg_id)"
else
  if ! cfg_id=$(gh api "orgs/$ORG/code-security/configurations" --jq "[.[] | select(.name==\"$CFG_NAME\") | .id][0] // empty" 2>/dev/null); then
    fail "read existing code security configuration; do not create duplicates" ""
    cfg_id=""
  elif is_id "$cfg_id"; then
    ok "code security configuration '$CFG_NAME' already exists (id $cfg_id)"
  else
    base='"name": "'"$CFG_NAME"'", "description": "Dependabot, secret scanning + push protection, private vulnerability reporting",
          "dependency_graph": "enabled", "dependabot_alerts": "enabled", "dependabot_security_updates": "enabled",
          "secret_scanning": "enabled", "secret_scanning_push_protection": "enabled",
          "private_vulnerability_reporting": "enabled", "code_scanning_default_setup": "not_set", "enforcement": "enforced"'
    # Try with the extra secret-scanning checks first; fall back if the plan does not offer them.
    # Require a successful HTTP/CLI exit *and* a numeric .id. Error bodies
    # can contain unrelated ids; never interpret those as created resources.
    if out=$(gh api --method POST "orgs/$ORG/code-security/configurations" --input - --jq .id 2>&1 <<<"{$base,
               \"secret_scanning_validity_checks\": \"enabled\", \"secret_scanning_non_provider_patterns\": \"enabled\"}") && is_id "$out"; then
      cfg_id=$out
    elif out=$(gh api --method POST "orgs/$ORG/code-security/configurations" --input - --jq .id 2>&1 <<<"{$base}") && is_id "$out"; then
      cfg_id=$out
    else
      fail "code security configuration '$CFG_NAME'" "$out"; cfg_id=""
    fi
    if is_id "$cfg_id"; then ok "code security configuration '$CFG_NAME' created (id $cfg_id)"; fi
  fi
fi

# ---------------------------------------------------------------- 2. profile README
echo "== profile README ($ORG/.github)"
if ! gh api "repos/$ORG/.github" --silent 2>/dev/null; then
  json POST "orgs/$ORG/repos" "repository $ORG/.github" \
    <<<'{"name": ".github", "description": "Organization profile and default community files", "visibility": "public", "auto_init": true, "has_wiki": false, "has_projects": false}'
  sleep 3
fi
readme=$(cat <<'MD'
## Orchnes 360

Open-source **Agent Skills** for software development, research, security and business workflows.
The skills describe reusable procedures and approval boundaries for compatible agents, including Claude Code, Codex, Cursor, Copilot and Gemini CLI. They are not a hosted autonomous service.

[![Website](https://img.shields.io/badge/web-orchnes.com-111111)](https://orchnes.com)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-orchnes-0A66C2)](https://www.linkedin.com/company/orchnes)
[![Instagram](https://img.shields.io/badge/Instagram-orchnesai-E4405F)](https://www.instagram.com/orchnesai)

| Repository | What it is |
|---|---|
| [**orchnes-360**](https://github.com/orchnesai/orchnes-360) | 26 skills: planning, software engineering, security, infrastructure, company setup, commerce, growth, research, analysis, daily assistant |
| [**orchnes-cli**](https://github.com/orchnesai/orchnes-cli) | Rust CLI: validate, install and export skills to nine formats, route tasks to model tiers, and call supported OpenAI-compatible or Anthropic models |

**Get started:** see the [installation guide](https://github.com/orchnesai/orchnes-360#install) for your tool, or [try the CLI locally without a model API key](https://github.com/orchnesai/orchnes-cli#first-run-a-portable-skill-no-api-key). The CLI and skills are MIT-licensed; external model providers may charge for inference.

**Principles:** short and evidence-based answers, no false "done", human approval for irreversible steps, lowest-cost option first.

MIT licensed · [Contributing](https://github.com/orchnesai/.github/blob/main/CONTRIBUTING.md) · [Security](https://github.com/orchnesai/.github/blob/main/SECURITY.md) · [Support](https://github.com/orchnesai/.github/blob/main/SUPPORT.md)
MD
)
sha=$(gh api "repos/$ORG/.github/contents/profile/README.md" --jq .sha 2>/dev/null || true)
content=$(printf '%s\n' "$readme" | base64 | tr -d '\n')
if [ -n "$sha" ]; then
  ok "existing profile README preserved (update through its normal review flow)"
else
  gh api --method PUT "repos/$ORG/.github/contents/profile/README.md" -f message="Add profile README" \
    -f content="$content" --silent 2>/dev/null && ok "profile README added" || fail "profile README" ""
fi

# ---------------------------------------------------------------- 3. move repositories
echo "== move repositories into $ORG"
for repo in "${REPOS[@]}"; do
  if gh api "repos/$ORG/$repo" --jq .owner.login 2>/dev/null | grep -qx "$ORG"; then
    ok "$repo already in $ORG"; continue
  fi
  if gh api --method POST "repos/$OLD_OWNER/$repo/transfer" -f new_owner="$ORG" --silent 2>/dev/null; then
    confirmed=false
    for _ in $(seq 1 30); do
      if gh api "repos/$ORG/$repo" --jq .owner.login 2>/dev/null | grep -qx "$ORG"; then
        confirmed=true
        break
      fi
      sleep 2
    done
    if [ "$confirmed" = true ]; then
      ok "$OLD_OWNER/$repo → $ORG/$repo (old links redirect; do not create a new $OLD_OWNER/$repo)"
    else
      fail "transfer of $repo: owner read-back did not confirm the request" ""
    fi
  else
    fail "transfer of $repo" ""
  fi
done

is_id "${cfg_id:-}" && {
  json POST "orgs/$ORG/code-security/configurations/$cfg_id/attach" "security defaults attached to all repos" <<<'{"scope": "all"}'
  json PUT "orgs/$ORG/code-security/configurations/$cfg_id/defaults" "security defaults applied to new repos" <<<'{"default_for_new_repos": "all"}'
}

# ---------------------------------------------------------------- 4. repositories
configure() {
  local repo=$1 desc=$2 homepage=$3 topics=$4 check=$5
  local R="repos/$ORG/$repo"
  echo "== $ORG/$repo"

  json PATCH "$R" "description, features, merge settings, secret scanning + push protection" <<EOF
{"description": "$desc", "homepage": "$homepage",
 "has_issues": true, "has_wiki": false, "has_projects": false, "has_discussions": true,
 "allow_merge_commit": false, "allow_squash_merge": true, "allow_rebase_merge": true,
 "allow_auto_merge": true, "delete_branch_on_merge": true, "allow_update_branch": true,
 "squash_merge_commit_title": "PR_TITLE", "squash_merge_commit_message": "PR_BODY",
 "security_and_analysis": {"secret_scanning": {"status": "enabled"},
                           "secret_scanning_push_protection": {"status": "enabled"}}}
EOF
  json PUT "$R/topics" "topics" <<<"{\"names\": $topics}"

  put "$R/vulnerability-alerts"             "Dependabot alerts"
  put "$R/automated-security-fixes"         "Dependabot security updates"
  put "$R/private-vulnerability-reporting"  "Private vulnerability reporting"

  json PUT "$R/actions/permissions/workflow" "Workflow token: read-only" \
    <<<'{"default_workflow_permissions": "read", "can_approve_pull_request_reviews": false}'
  json PUT "$R/actions/permissions/fork-pr-contributor-approval" "Fork PRs need approval for external contributors" \
    <<<'{"approval_policy": "all_external_contributors"}'

  if gh api "$R/rulesets" --jq '.[].name' 2>/dev/null | grep -qx "Protect main"; then
    ok "ruleset 'Protect main' already exists"
  else
    json POST "$R/rulesets" "ruleset 'Protect main' (no deletion/force-push, PR + CI '$check' required, admin bypass)" <<EOF
{"name": "Protect main", "target": "branch", "enforcement": "active",
 "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
 "bypass_actors": [{"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always"},
                   {"actor_id": 1, "actor_type": "OrganizationAdmin", "bypass_mode": "always"}],
 "rules": [
   {"type": "deletion"},
   {"type": "non_fast_forward"},
   {"type": "pull_request", "parameters": {"required_approving_review_count": 0,
     "dismiss_stale_reviews_on_push": true, "require_code_owner_review": false,
     "require_last_push_approval": false, "required_review_thread_resolution": true}},
   {"type": "required_status_checks", "parameters": {"strict_required_status_checks_policy": false,
     "required_status_checks": [{"context": "$check"}]}}]}
EOF
  fi
}

configure orchnes-360 \
  "MIT-licensed library of 26 reusable Agent Skills for AI coding assistants, research, security and operations. Documented installation for Claude Code, Codex, Cursor, Copilot and Gemini CLI." \
  "https://orchnes.com" \
  '["agent-skills","agentic-ai","ai","ai-agents","ai-tools","automation","claude","claude-code","codex","cursor","developer-tools","gemini-cli","github-copilot","llm","open-source","orchestration","prompt-engineering","skill-library","skills","software-engineering"]' \
  skills

configure orchnes-cli \
  "Open-source Rust CLI for Agent Skills: validate, install and export to nine formats, route tasks and call supported OpenAI-compatible or Anthropic models." \
  "https://orchnes.com" \
  '["agent-skills","agentic-ai","ai","ai-agents","anthropic","claude","claude-code","cli","codex","command-line-tool","cursor","developer-tools","llm","llm-gateway","llm-router","ollama","open-source","openai-compatible","orchestration","rust"]' \
  check

echo
if [ "$failures" -ne 0 ]; then
  printf 'Incomplete: %s operation(s) failed. Earlier operations may have applied; inspect actual settings before retrying.\n' "$failures" >&2
  exit 1
fi
echo "Requested API operations reported success. Still manual (web UI only):"
echo "  • Account $login: Settings → Password and authentication → enable 2FA"
echo "  • Then org $ORG: Settings → Authentication security → Require two-factor authentication"
echo "  • Claude GitHub app: give it access to the $ORG repositories (github.com/organizations/$ORG/settings/installations)"
echo "  • Do NOT enable CodeQL 'default setup' — each repo's CodeQL workflow already scans."
