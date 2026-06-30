"""
Small smoke-test suite for the candidate data transformer.

Run with:
    python3 -m pytest test_transformer.py -v
or just:
    python3 test_transformer.py
"""

import json
import subprocess
import sys
import os

ROOT = os.path.dirname(os.path.abspath(__file__))


def run_pipeline():
    result = subprocess.run(
        [
            sys.executable, os.path.join(ROOT, "transformer.py"),
            "--csv", os.path.join(ROOT, "recruiter_edge_cases.csv"),
            "--notes", os.path.join(ROOT, "recruiter_notes_edge_cases.txt"),
            "--config", os.path.join(ROOT, "config.json"),
        ],
        capture_output=True, text=True, check=True
    )
    return json.loads(result.stdout)


def by_name(records, name):
    return [r for r in records if r.get("full_name") == name]


def by_email(records, email):
    return [r for r in records if r.get("primary_email") == email]


def test_no_duplicate_candidates():
    records = run_pipeline()
    emails = [r["primary_email"] for r in records if r["primary_email"]]
    assert len(emails) == len(set(emails)), "duplicate primary_email in output"


def test_bad_phone_is_dropped_not_corrupted():
    records = run_pipeline()
    rec = by_name(records, "Bad Phone")[0]
    assert rec["phone"] is None, "garbage phone should normalize to null, not '+91...'"


def test_unknown_country_passthrough():
    records = run_pipeline()
    rec = by_name(records, "Unknown Country")[0]
    assert rec["location.country"] == "ATLANTIS"


def test_cross_source_merge_by_email():
    """'Duplicate A' (CSV, 2 rows) + 'Ghost Candidate' (notes) share dup@mail.com
    and must collapse into a single profile pulling from both sources."""
    records = run_pipeline()
    matches = by_email(records, "dup@mail.com")
    assert len(matches) == 1
    rec = matches[0]
    assert "AWS" in rec["skills"]  # only present in the notes source
    assert "React" in rec["skills"]  # added in the second CSV row


def test_same_name_different_email_not_merged():
    records = run_pipeline()
    matches = by_name(records, "Same Name")
    assert len(matches) == 2
    assert matches[0]["candidate_id"] != matches[1]["candidate_id"]


def test_conflicts_are_recorded_not_silently_dropped():
    records = run_pipeline()
    rec = by_email(records, "dup@mail.com")[0]
    discarded = [p for p in rec["provenance"] if p["method"] == "conflict_discarded"]
    assert len(discarded) > 0


def test_required_field_enforced():
    records = run_pipeline()
    for r in records:
        assert r.get("full_name"), "full_name is marked required in config.json"


def test_valid_phone_normalizes_to_e164():
    records = run_pipeline()
    rec = by_name(records, "CSV Only 1")[0]
    assert rec["phone"] == "+919876502001"


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    failures = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except AssertionError as e:
            failures += 1
            print(f"FAIL  {t.__name__}: {e}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    sys.exit(1 if failures else 0)
