import csv
import re
import sys
from typing import List, Dict, Any

from utils import is_valid_email


def parse_recruiter_csv(file_path: str) -> List[Dict[str, Any]]:
    """
    Parses structured recruiter CSV into internal canonical format.
    """

    records = []

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)

            for row in reader:

                try:
                    years = float(row.get("years_experience")) if row.get("years_experience") else None
                except ValueError:
                    years = None

                records.append({

                    "full_name": row.get("name"),

                    "emails": [row.get("email")] if row.get("email") and is_valid_email(row.get("email")) else [],

                    "phones": [row.get("phone")] if row.get("phone") else [],

                    "location": {
                        "city": row.get("location_city"),
                        "region": row.get("location_region"),
                        "country": row.get("location_country")
                    },

                    "links": {
                        "linkedin": row.get("linkedin"),
                        "github": row.get("github"),
                        "portfolio": row.get("portfolio"),
                        "other": []
                    },

                    "headline": row.get("headline"),

                    "years_experience": years,

                    "experience": [
                        {
                            "company": row.get("current_company"),
                            "title": row.get("title"),
                            "start": None,
                            "end": None,
                            "summary": None
                        }
                    ] if row.get("current_company") or row.get("title") else [],

                    "education": [
                        {
                            "institution": row.get("education_institution"),
                            "degree": row.get("education_degree"),
                            "field": None,
                            "end_year": None
                        }
                    ] if row.get("education_institution") else [],

                    "skills": [
                        s.strip()
                        for s in row.get("skills", "").split(",")
                        if s.strip()
                    ],

                    "source": "recruiter_csv",

                    "base_confidence": 0.90
                })

    except Exception as e:
        print(f"CSV Parsing Error: {e}", file=sys.stderr)

    return records


def parse_recruiter_notes(file_path: str) -> List[Dict[str, Any]]:
    """
    Parses recruiter notes (.txt) using regex extraction.
    """

    records = []

    try:

        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()

        candidates = re.split(r"(?=Candidate:)", text)

        for block in candidates:

            if not block.strip():
                continue

            name = re.search(r"Candidate:\s*(.+)", block)

            email = re.search(r"Email:\s*([\w\.-]+@[\w\.-]+)", block)

            headline = re.search(r"Headline:\s*(.+)", block)

            skills = re.search(r"Skills:\s*(.+)", block)

            skills_list = []

            if skills:
                skills_list = [
                    s.strip()
                    for s in skills.group(1).split(",")
                    if s.strip()
                ]

            records.append({

                "full_name": name.group(1).strip() if name else None,

                "emails": [email.group(1)] if email and is_valid_email(email.group(1)) else [],

                "phones": [],

                "location": {
                    "city": None,
                    "region": None,
                    "country": None
                },

                "links": {
                    "linkedin": None,
                    "github": None,
                    "portfolio": None,
                    "other": []
                },

                "headline": headline.group(1).strip() if headline else None,

                "years_experience": None,

                "experience": [],

                "education": [],

                "skills": skills_list,

                "source": "recruiter_notes",

                "base_confidence": 0.60

            })

    except Exception as e:
        print(f"Notes Parsing Error: {e}", file=sys.stderr)

    return records