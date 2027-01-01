"""Run the historical bootstrap ONLY against a fake in-process gh function."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts/github-setup.sh"
BASH = shutil.which("bash")

STUB = r'''
gh() {
  printf '%s\n' "$*" >> "$HOME/requests.log"
  case "$*" in
    "api user --jq .login") printf '%s\n' "fixture-owner" ;;
    "api orgs/orchnesai/memberships/fixture-owner --jq .role")
      printf '%s\n' admin
      if [ "$CASE" = role ]; then return 1; fi ;;
    "api -i user") printf '%s\n' 'X-OAuth-Scopes: admin:org' ;;
    "api --method PATCH orgs/orchnesai --input -" )
      cat >/dev/null
      if [ "$CASE" = reject ]; then printf '%s\n' '{"message":"fixture rejection"}' >&2; return 1; fi ;;
    "api orgs/orchnesai/code-security/configurations/defaults --jq "*)
      if [ "$CASE" = multiple_default_ids ]; then if [[ "$*" == *'[0]'* ]]; then printf '%s\n' 17; else printf '%s\n' 17 18; fi; return 0; fi
      if [ "$CASE" = multiple_named_ids ] || [ "$CASE" = later_page ]; then return 0; fi
      if [ "$CASE" = invalid_default_id ]; then printf '%s\n' unexpected; return 0; fi
      if [ "$CASE" = invalid_named_id ]; then return 0; fi
      if [ "$CASE" = configlookup ]; then printf '%s\n' 77; return 1; fi
      if [ "$CASE" != config ]; then printf '%s\n' 17; fi ;;
    "api orgs/orchnesai/code-security/configurations --jq "*)
      if [ "$CASE" = invalid_named_id ]; then printf '%s\n' unexpected; fi
      if [ "$CASE" = multiple_named_ids ]; then if [[ "$*" == *'[0]'* ]]; then printf '%s\n' 19; else printf '%s\n' 19 20; fi; fi
      if [ "$CASE" = later_page ] && [[ "$*" == *--paginate* ]]; then printf '%s\n' 19; fi ;;
    "api --method POST orgs/orchnesai/code-security/configurations --input -"*)
      cat >/dev/null; printf '%s\n' '{"id":77,"message":"fixture rejected"}'; return 1 ;;
    "api repos/orchnesai/.github --silent")
      if [ "$CASE" = profile_lookup ]; then return 1; fi ;;
    "api repos/orchnesai/.github/contents/profile/README.md --jq .sha")
      if [ "$CASE" = readme_lookup ]; then return 1; fi
      printf '%s\n' existing ;;
    "api repos/orchnesai/orchnes-360 --jq .owner.login")
      if [ "$CASE" = owner_lookup ]; then return 1; fi
      if [ "$CASE" = transfer ]; then printf '%s\n' orchnes; else printf '%s\n' orchnesai; fi ;;
    "api repos/orchnesai/orchnes-cli --jq .owner.login") printf '%s\n' orchnesai ;;
    "api repos/orchnesai/"*"/rulesets --jq "*)
      if [ "$CASE" = rules_lookup ]; then return 1; fi
      printf '%s\n' 'Protect main' ;;
    *) : ;;
  esac
}
sleep() { :; }
# Enforce local fake provider; actual gh is never used.
[ "$(type -t gh)" = function ] || exit 90
source "$1"
'''


@unittest.skipUnless(BASH, "Bash required")
class BootstrapTests(unittest.TestCase):
    def simulate(self, case):
        with tempfile.TemporaryDirectory() as directory:
            # Scrub inherited credentials and deny fallback to a real CLI.
            shadow = Path(directory) / "gh"
            shadow.write_text("#!/bin/sh\nexit 99\n")
            shadow.chmod(0o700)
            result = subprocess.run(
                [BASH, "-c", STUB, "bootstrap-fixture", str(SCRIPT)],
                env={"PATH": directory + os.pathsep + os.environ.get("PATH", ""),
                     "CASE": case, "HOME": directory, "GH_CONFIG_DIR": directory,
                     "LANG": "C.UTF-8"},
                capture_output=True, text=True, timeout=10,
            )
            result.requests = (Path(directory) / "requests.log").read_text().splitlines()
            return result

    def test_failed_mutator_cannot_report_overall_success(self):
        r = self.simulate("reject")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("fixture rejection", r.stdout)

    def test_transfer_without_owner_readback_cannot_report_success(self):
        r = self.simulate("transfer")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertNotIn("✔ orchnes/orchnes-360 → orchnesai/orchnes-360", r.stdout)

    def test_failed_configuration_with_numeric_id_cannot_be_used(self):
        r = self.simulate("config")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertNotIn("created (id 77)", r.stdout)

    def test_failed_role_query_cannot_authorize_admin_mutation(self):
        r = self.simulate("role")
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("== organization", r.stdout)

    def test_failed_default_config_lookup_cannot_reuse_reported_id(self):
        r = self.simulate("configlookup")
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("reusing the organization's default configuration (id 77)", r.stdout)

    def test_uncertain_profile_lookup_does_not_create_or_modify_profile(self):
        r = self.simulate("profile_lookup")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(any("--method POST orgs/orchnesai/repos" in x or
                             "--method PUT repos/orchnesai/.github/contents" in x
                             for x in r.requests))

    def test_uncertain_readme_lookup_does_not_replace_profile(self):
        r = self.simulate("readme_lookup")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(any("--method PUT repos/orchnesai/.github/contents" in x for x in r.requests))

    def test_uncertain_owner_lookup_does_not_transfer_or_configure(self):
        r = self.simulate("owner_lookup")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(any("--method POST repos/orchnes/orchnes-360/transfer" in x or
                             "--method PATCH repos/orchnesai/orchnes-360" in x for x in r.requests))

    def test_uncertain_ruleset_lookup_does_not_create_ruleset(self):
        r = self.simulate("rules_lookup")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(any("--method POST" in x and "/rulesets" in x for x in r.requests))

    def test_ambiguous_configuration_create_is_not_retried(self):
        r = self.simulate("config")
        self.assertNotEqual(r.returncode, 0)
        attempts = [x for x in r.requests if "--method POST orgs/orchnesai/code-security/configurations --input" in x]
        self.assertEqual(len(attempts), 1)

    def test_nonempty_unrecognized_configuration_id_does_not_create(self):
        for case in ("invalid_default_id", "invalid_named_id"):
            with self.subTest(case=case):
                r = self.simulate(case)
                self.assertNotEqual(r.returncode, 0)
                self.assertFalse(any("--method POST orgs/orchnesai/code-security/configurations --input" in x
                                     for x in r.requests))

    def test_complete_configuration_lookup_finds_existing_later_page(self):
        r = self.simulate("later_page")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("already exists (id 19)", r.stdout)
        self.assertFalse(any("--method POST orgs/orchnesai/code-security/configurations --input" in x for x in r.requests))
        reads = [x for x in r.requests if x.startswith("api orgs/orchnesai/code-security/configurations")]
        self.assertTrue(all("--paginate" in x for x in reads))

    def test_multiple_configuration_identities_require_reconciliation(self):
        for case in ("multiple_default_ids", "multiple_named_ids"):
            with self.subTest(case=case):
                r = self.simulate(case)
                self.assertNotEqual(r.returncode, 0)
                self.assertFalse(any("--method POST orgs/orchnesai/code-security/configurations/" in x or
                                     "--method POST orgs/orchnesai/code-security/configurations --input" in x for x in r.requests))

    def test_successful_stub_returns_zero(self):
        r = self.simulate("success")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
