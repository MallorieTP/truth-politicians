"""Small, offline Django suite for public pull requests."""

import os
import sys
from pathlib import Path

import django
from django.core.management import call_command
from django.test.runner import DiscoverRunner

# Minimum counts keep a missing or empty group from silently passing.
GROUPS = {
    "test_public_tool_configuration": 6,
    "test_evidence_vault": 7,
    "test_public_xml_safety": 5,
    "test_vote_consistency": 8,
    "test_night_ui_and_nominal.NominalTests": 3,
    "test_matrix_01_23": 23,
    "test_collective_missing_votes": 2,
    "test_provenance": 31,
    "test_provenance_dependencies": 15,
    "test_catalogue_provenance_v2": 8,
    "test_personal_vote_selection": 6,
}


class PublicRunner(DiscoverRunner):
    def load_tests_for_label(self, label, discover_kwargs):
        tests = super().load_tests_for_label(label, discover_kwargs)
        minimum = GROUPS[label.removeprefix("atelier.tests.")]
        count = tests.countTestCases()
        if count < minimum:
            raise SystemExit(f"{label} has {count} tests, expected at least {minimum}")
        return tests

    def suite_result(self, suite, result, **kwargs):
        failures = super().suite_result(suite, result, **kwargs)
        incomplete = len(result.skipped) + len(result.expectedFailures)
        if incomplete or result.testsRun != suite.countTestCases() or not result.testsRun:
            self.log("Incomplete run, skipped tests or expected failures")
            return 1
        return failures


def main():
    guard = sys.modules.get("sitecustomize")
    expected = Path(__file__).resolve().parent / "scripts/offline_guard/sitecustomize.py"
    if (
        guard is None
        or Path(guard.__file__).resolve() != expected
        or guard.ALLOW_LOOPBACK
        or os.environ.get("DV_ENV") != "test"
        or os.environ.get("DV_NETWORK_MODE") != "disabled"
        or os.environ.get("DV_DATABASE_PATH") != ":memory:"
    ):
        raise SystemExit("Require the project offline guard, test settings and in-memory SQLite")

    os.environ["DJANGO_SETTINGS_MODULE"] = "dv_project.settings"
    django.setup()
    call_command("check")
    call_command("makemigrations", check=True, dry_run=True, interactive=False)

    runner = PublicRunner(interactive=False)
    labels = ["atelier.tests." + group for group in GROUPS]
    return int(bool(runner.run_tests(labels)))


if __name__ == "__main__":
    sys.exit(main())
