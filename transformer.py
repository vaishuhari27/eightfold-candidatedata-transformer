from tabulate import tabulate
import os
import json
import argparse
import sys

from parser import (
    parse_recruiter_csv,
    parse_recruiter_notes
)

from canonical import (
    build_canonical_profiles
)

from projection import (
    project_canonical_to_spec
)


def main():

    parser = argparse.ArgumentParser(
        description="Eightfold Candidate Data Transformer"
    )

    parser.add_argument(
        "--csv",
        help="Recruiter CSV file"
    )

    parser.add_argument(
        "--notes",
        help="Recruiter Notes text file"
    )

    parser.add_argument(
        "--config",
        required=True,
        help="Projection configuration JSON"
    )

    args = parser.parse_args()

    #####################################################
    # Load configuration
    #####################################################

    try:

        with open(args.config, "r", encoding="utf-8") as f:
            config = json.load(f)

    except Exception as e:

        print(f"Config Error : {e}", file=sys.stderr)
        sys.exit(1)

    #####################################################
    # Read input sources
    #####################################################

    raw_records = []

    if args.csv:
        raw_records.extend(
            parse_recruiter_csv(args.csv)
        )

    if args.notes:
        raw_records.extend(
            parse_recruiter_notes(args.notes)
        )

    #####################################################
    # Build canonical profiles
    #####################################################

    canonical_profiles = build_canonical_profiles(
        raw_records
    )

    #####################################################
    # Apply runtime projection
    #####################################################

    projected_profiles = project_canonical_to_spec(
        canonical_profiles,
        config
    )

    # ---------------------------------------------------
    # Display Summary Table (Canonical Profiles)
    # ---------------------------------------------------

    print("\n" + "=" * 100)
    print("FINAL CANONICAL CANDIDATE PROFILES")
    print("=" * 100)

    table = []

    for p in canonical_profiles:

        location = ", ".join(
            filter(None, [
                p["location"].get("city"),
                p["location"].get("region"),
                p["location"].get("country")
            ])
        )

        table.append([
            p.get("candidate_id"),
            p.get("full_name"),
            ", ".join(p.get("emails", [])),
            ", ".join(p.get("phones", [])),
            location,
            p.get("headline"),
            len(p.get("skills", [])),
            p.get("overall_confidence")
        ])

    print(tabulate(
        table,
        headers=[
            "Candidate ID",
            "Name",
            "Email",
            "Phone",
            "Location",
            "Headline",
            "Skills",
            "Confidence"
        ],
        tablefmt="grid"
    ))

    # ---------------------------------------------------
    # Save Projected JSON Output
    # ---------------------------------------------------

    os.makedirs("output", exist_ok=True)

    with open("output/output.json", "w", encoding="utf-8") as f:
        json.dump(
            projected_profiles,
            f,
            indent=4,
            ensure_ascii=False
        )

    print(f"\nProcessed {len(canonical_profiles)} candidates successfully.")
    print("✓ JSON written to output/output.json")
    print("✓ Pipeline completed successfully.")


if __name__ == "__main__":
    main()