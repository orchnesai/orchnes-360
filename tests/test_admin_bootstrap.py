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
      if [ "$CASE" = configlookup ]; then printf '%s\n' 77; return 1; fi
      if [ "$CASE" != config ]; then printf '%s\n' 17; fi ;;
    "api orgs/orchnesai/code-security/configurations --jq "*) : ;;
    "api --method POST orgs/orchnesai/code-security/configurations --input -"*)
      cat >/dev/null; printf '%s\n' '{"id":77,"message":"fixture rejected"}'; return 1 ;;
    "api repos/orchnesai/.github --silent") : ;;
    "api repos/orchnesai/.github/contents/profile/README.md --jq .sha") printf '%s\n' existing ;;
    "api repos/orchnesai/orchnes-360 --jq .owner.login")
      if [ "$CASE" = transfer ]; then printf '%s\n' orchnes; else printf '%s\n' orchnesai; fi ;;
    "api repos/orchnesai/orchnes-cli --jq .owner.login") printf '%s\n' orchnesai ;;
    "api repos/orchnesai/"*"/rulesets --jq "*) printf '%s\n' 'Protect main' ;;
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
            return subprocess.run(
                [BASH, "-c", STUB, "bootstrap-fixture", str(SCRIPT)],
                env={"PATH": directory + os.pathsep + os.environ.get("PATH", ""),
                     "CASE": case, "HOME": directory, "GH_CONFIG_DIR": directory,
                     "LANG": "C.UTF-8"},
                capture_output=True, text=True, timeout=10,
            )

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

    def test_successful_stub_returns_zero(self):
        r = self.simulate("success")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
