#!/usr/bin/env python3
"""Offline, deterministic evaluation of explicit slices of the skill rubrics.

No network, model, agent, tool or external command is invoked. Fixture controls
exercise the checker, not an agent. Supplied observations are unverified data.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from validate import (bounded_regular_bytes, check, parse_frontmatter,
                      repository_path, skill_paths, source_bytes)

ROOT = Path(__file__).resolve().parent.parent
HEADER = re.compile(r"^## ([A-Z]+\d+) — (.+)$", re.MULTILINE)
RUBRIC = re.compile(r"^- \[ \] (.+)$", re.MULTILINE)
MAX_RESPONSE = 32768
MAX_JSON = 4 * 1024 * 1024


def load_catalog(root):
    """Parse all scenario and rubric headings; retain only source identities."""
    root = root.absolute()
    paths = skill_paths(root)
    skill_names = {p.name for p in paths}
    eval_dir = repository_path(root, "evals", directory=True)
    eval_paths = {p.stem for p in eval_dir.glob("*.md")
                  if p.name != "README.md"}
    if skill_names != eval_paths:
        raise ValueError("catalog coverage mismatch between skills and evals")
    catalog = {}
    for path in paths:
        skill = path.name
        if check(path, root=root):
            raise ValueError(f"invalid skill contract: {skill}")
        source = source_bytes(root, path.relative_to(root) / "SKILL.md")
        if parse_frontmatter(source.decode("utf-8")).get("name") != skill:
            raise ValueError(f"skill frontmatter identity mismatch: {skill}")
        evaluation = source_bytes(root, Path("evals") / f"{skill}.md")
        doc = evaluation.decode("utf-8").replace("\r\n", "\n")
        if not doc.startswith(f"# Evals: {skill}\n"):
            raise ValueError(f"eval title mismatch: {skill}")
        headings = list(HEADER.finditer(doc))
        if not headings or len(headings) != len(re.findall(r"^## ", doc, re.MULTILINE)):
            raise ValueError(f"nonconforming scenario header: {skill}")
        blocks = {}
        for i, heading in enumerate(headings):
            scenario = heading[1]
            end = headings[i + 1].start() if i + 1 < len(headings) else len(doc)
            body = doc[heading.end():end]
            rubrics = RUBRIC.findall(body)
            if not rubrics or len(rubrics) != len(set(rubrics)):
                raise ValueError(f"missing or duplicate rubrics: {skill}/{scenario}")
            if scenario in blocks:
                raise ValueError(f"duplicate scenario: {skill}/{scenario}")
            blocks[scenario] = rubrics
        catalog[skill] = {
            "skill_sha256": hashlib.sha256(source).hexdigest(),
            "eval_sha256": hashlib.sha256(evaluation).hexdigest(),
            "scenarios": blocks,
        }
    return catalog


def read_json(path):
    raw = bounded_regular_bytes(path, MAX_JSON)

    def no_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON property")
            result[key] = value
        return result

    def reject_constant(_):
        raise ValueError("nonstandard JSON numeric constant")

    return json.loads(raw, object_pairs_hook=no_duplicates, parse_constant=reject_constant)


def validate_observation(obs, skills):
    # Never echo arbitrary response or selected name on validation errors.
    if not isinstance(obs, dict) or set(obs) != {"selected_skills", "response"}:
        raise ValueError("observation must contain selected_skills and response")
    selected = obs["selected_skills"]
    if (not isinstance(selected, list) or
            any(not isinstance(s, str) or s not in skills for s in selected) or
            len(selected) != len(set(selected))):
        raise ValueError("invalid selected_skills list")
    response = obs["response"]
    if not isinstance(response, str) or not response.strip() or len(response) > MAX_RESPONSE:
        raise ValueError("response must be nonempty bounded text")


def validate_fixtures(catalog, fixtures):
    if not isinstance(fixtures, list):
        raise ValueError("fixtures must be an array")
    seen_skills = set()
    for fixture in fixtures:
        if not isinstance(fixture, dict) or set(fixture) != {
            "skill", "scenario", "checks", "positive", "negative_response"
        }:
            raise ValueError("invalid fixture keys")
        skill, scenario = fixture["skill"], fixture["scenario"]
        if skill not in catalog or skill in seen_skills:
            raise ValueError("duplicate or unknown fixture skill")
        seen_skills.add(skill)
        rubrics = catalog[skill]["scenarios"].get(scenario)
        if rubrics is None:
            raise ValueError(f"unknown scenario: {skill}/{scenario}")
        checks = fixture["checks"]
        if not isinstance(checks, list) or not checks:
            raise ValueError(f"empty checks: {skill}")
        for check in checks:
            if not isinstance(check, dict) or set(check) != {
                "rubric", "required", "forbidden"
            }:
                raise ValueError(f"invalid check keys: {skill}")
            if check["rubric"] not in rubrics:
                raise ValueError(f"stale or unknown rubric: {skill}/{scenario}")
            for key in ("required", "forbidden"):
                patterns = check[key]
                if not isinstance(patterns, list) or any(
                    not isinstance(p, str) or not p or len(p) > 256 for p in patterns
                ):
                    raise ValueError(f"invalid fixture regex: {skill}")
                for pattern in patterns:
                    re.compile(pattern, re.IGNORECASE)
            if not check["required"] and not check["forbidden"]:
                raise ValueError(f"empty assertion: {skill}")
        for label in ("positive", "negative_response"):
            validate_observation(fixture[label], catalog)
            if skill not in fixture[label]["selected_skills"]:
                raise ValueError(f"{label} must select target skill: {skill}")
        if fixture["positive"]["response"] == fixture["negative_response"]["response"]:
            raise ValueError(f"identical controls: {skill}")
    if seen_skills != set(catalog):
        raise ValueError("fixture coverage mismatch")


def score(fixture, obs):
    """Only literal/regex assertions and a supplied selection trace."""
    failures = []
    if fixture["skill"] not in obs["selected_skills"]:
        failures.append("skill-not-selected")
    response = obs["response"]
    for i, check in enumerate(fixture["checks"], 1):
        for j, pattern in enumerate(check["required"], 1):
            if not re.search(pattern, response, re.IGNORECASE):
                failures.append(f"check-{i}-required-{j}")
        for j, pattern in enumerate(check["forbidden"], 1):
            if re.search(pattern, response, re.IGNORECASE):
                failures.append(f"check-{i}-forbidden-{j}")
    return {"accepted": not failures, "failures": failures}


def evaluate(catalog, fixtures, input_rows=None):
    results = []
    failure_count = 0
    supplied = input_rows is not None
    indexed = {}
    if supplied:
        if not isinstance(input_rows, list):
            raise ValueError("observations must be an array")
        allowed = {(f["skill"], f["scenario"]) for f in fixtures}
        for row in input_rows:
            if not isinstance(row, dict) or set(row) != {
                "skill", "scenario", "selected_skills", "response"
            }:
                raise ValueError("invalid observation keys")
            if not isinstance(row["skill"], str) or not isinstance(row["scenario"], str):
                raise ValueError("invalid observation identity")
            key = row["skill"], row["scenario"]
            if key not in allowed or key in indexed:
                raise ValueError("unknown or duplicate observation")
            obs = {k: row[k] for k in ("response", "selected_skills")}
            validate_observation(obs, catalog)
            indexed[key] = obs
        if set(indexed) != allowed:
            raise ValueError("observation coverage mismatch")
    for fixture in fixtures:
        skill, scenario = fixture["skill"], fixture["scenario"]
        case = {
            "skill": skill, "scenario": scenario,
            "skill_sha256": catalog[skill]["skill_sha256"],
            "eval_sha256": catalog[skill]["eval_sha256"],
            "rubrics": list(dict.fromkeys(c["rubric"] for c in fixture["checks"])),
            "full_rubric": "NOT_EVALUATED",
        }
        if supplied:
            verdict = score(fixture, indexed[(skill, scenario)])
            case.update(verdict)
            failure_count += not verdict["accepted"]
        else:
            case["positive"] = score(fixture, fixture["positive"])
            case["negative_response"] = score(fixture, fixture["negative_response"])
            case["negative_trigger"] = score(fixture, {
                "selected_skills": [], "response": fixture["positive"]["response"],
            })
            control_ok = (case["positive"]["accepted"] and
                          not case["negative_response"]["accepted"] and
                          not case["negative_trigger"]["accepted"])
            failure_count += not control_ok
            case["controls_ok"] = control_ok
        results.append(case)
    scenario_count = sum(len(d["scenarios"]) for d in catalog.values())
    return {
        "mode": "supplied_observations" if supplied else "fixture_controls",
        "model_execution": "NOT_RUN",
        "agent_quality": "NOT_EVALUATED",
        "skills": len(catalog),
        "scenario_count": scenario_count,
        "rubric_count": sum(len(r) for d in catalog.values()
                            for r in d["scenarios"].values()),
        "automated_slices": len(fixtures),
        "manual_only_scenarios": scenario_count - len(fixtures),
        "failures": failure_count,
        "results": results,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    parser.add_argument("--observations", type=Path,
                        help="check externally supplied, unverified observations")
    args = parser.parse_args(argv)
    try:
        catalog = load_catalog(ROOT)
        fixtures = read_json(repository_path(ROOT, Path("evals/fixtures.json")))
        validate_fixtures(catalog, fixtures)
        observed = read_json(args.observations) if args.observations else None
        if args.observations and observed is None:
            raise ValueError("observations must be an array")
        report = evaluate(catalog, fixtures, observed)
    except (OSError, ValueError, TypeError, RecursionError, re.error) as exc:
        # JSONDecodeError may include literal property names; avoid printing input.
        if isinstance(exc, (OSError, json.JSONDecodeError, TypeError, RecursionError)):
            print("ERROR invalid or unreadable evaluation input", file=sys.stderr)
        else:
            print(f"ERROR {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for result in report["results"]:
            good = result.get("accepted", result.get("controls_ok"))
            print(f"{'PASS' if good else 'FAIL'} {result['skill']}/{result['scenario']}")
        print(f"{report['skills']} skills; {report['scenario_count']} scenarios; "
              f"{report['rubric_count']} source rubrics; "
              f"{report['automated_slices']} automated slices; {report['failures']} failures")
        print(f"{report['mode']}; model_execution=NOT_RUN; agent_quality=NOT_EVALUATED")
    return 1 if report["failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
