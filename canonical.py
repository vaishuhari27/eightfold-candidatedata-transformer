from typing import List, Dict, Any
from utils import generate_candidate_id, format_canonical_skill, normalize_name_key

SOURCE_CONFIDENCE = {
    "recruiter_csv": 0.90,
    "recruiter_notes": 0.60
}


def get_match_key(rec: Dict[str, Any]):
    """
    Determines which bucket a raw record belongs to.

    Falls back through email -> phone -> linkedin -> github -> a loosely
    normalized name, so that a candidate appearing in one source with an
    email and in another source without one (but with a matching phone,
    linkedin, etc.) still gets merged into a single profile instead of
    becoming a duplicate.
    """

    if rec["emails"]:
        return ("email", rec["emails"][0].strip().lower())

    if rec["phones"]:
        digits = "".join(ch for ch in rec["phones"][0] if ch.isdigit())
        if len(digits) >= 7:
            return ("phone", digits[-10:])

    linkedin = rec.get("links", {}).get("linkedin")
    if linkedin:
        return ("linkedin", linkedin.strip().lower())

    github = rec.get("links", {}).get("github")
    if github:
        return ("github", github.strip().lower())

    name_key = normalize_name_key(rec.get("full_name"))
    if name_key:
        return ("name", name_key)

    return None


def build_canonical_profiles(raw_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    profiles = {}

    for rec in raw_records:
        key = get_match_key(rec)
        if not key:
            continue

        if key not in profiles:
            profiles[key] = {
                "candidate_id": generate_candidate_id(f"{key[0]}:{key[1]}"),
                "full_name": None,
                "emails": [],
                "phones": [],
                "location": {"city": None, "region": None, "country": None},
                "links": {"linkedin": None, "github": None, "portfolio": None, "other": []},
                "headline": None,
                "years_experience": None,
                "skills": [],
                "experience": [],
                "education": [],
                "provenance": [],
                "overall_confidence": 0.0,
                "_tracker": {},
                "_last_source": {},
                "_sources": set(),
                "_conflicts": 0
            }

        p = profiles[key]
        src = rec["source"]
        conf = SOURCE_CONFIDENCE.get(src, rec.get("base_confidence", 0.5))
        p["_sources"].add(src)

        def add_provenance(field, value, method):
            p["provenance"].append({
                "field": field,
                "value": value,
                "source": src,
                "method": method,
                "confidence": conf
            })

        def update_scalar(field, value):
            if value in (None, "", []):
                return

            prev = p.get(field)
            prev_src = p["_last_source"].get(field)
            tracker = p["_tracker"].get(field, -1)

            is_conflict = (
                prev not in (None, "", []) and
                prev != value and
                not (prev_src == src and prev == value)
            )
            if is_conflict:
                p["_conflicts"] += 1

            # Higher-confidence source wins. On an exact tie, prefer the
            # value already present (first-write-wins) instead of
            # silently overwriting with no record of the tie.
            if conf > tracker or (conf == tracker and prev in (None, "", [])):
                p[field] = value
                p["_tracker"][field] = conf
                p["_last_source"][field] = src
                add_provenance(field, value, "highest_confidence")
            elif is_conflict:
                # Lower/tied confidence value lost - still record that we
                # saw it, so the conflict is traceable.
                add_provenance(field, value, "conflict_discarded")

        update_scalar("full_name", rec["full_name"])
        update_scalar("headline", rec["headline"])
        update_scalar("years_experience", rec["years_experience"])

        for part, value in rec["location"].items():
            if value:
                t = f"location.{part}"
                tracker = p["_tracker"].get(t, -1)
                if conf > tracker:
                    p["location"][part] = value
                    p["_tracker"][t] = conf
                    add_provenance(t, value, "highest_confidence")

        for part, value in rec["links"].items():
            if value and part != "other":
                t = f"links.{part}"
                tracker = p["_tracker"].get(t, -1)
                if conf > tracker:
                    p["links"][part] = value
                    p["_tracker"][t] = conf
                    add_provenance(t, value, "highest_confidence")

        for email in rec["emails"]:
            if email not in p["emails"]:
                p["emails"].append(email)
                add_provenance("emails", email, "union_merge")

        for phone in rec["phones"]:
            if phone and phone not in p["phones"]:
                p["phones"].append(phone)
                add_provenance("phones", phone, "union_merge")

        for exp in rec["experience"]:
            if exp not in p["experience"]:
                p["experience"].append(exp)
                add_provenance("experience", exp, "append_unique")

        for edu in rec["education"]:
            if edu not in p["education"]:
                p["education"].append(edu)
                add_provenance("education", edu, "append_unique")

        for skill in rec["skills"]:
            skill = format_canonical_skill(skill)
            if not skill:
                continue
            existing = next((x for x in p["skills"] if x["name"] == skill), None)
            if existing:
                if src not in existing["sources"]:
                    existing["sources"].append(src)
                existing["confidence"] = max(existing["confidence"], conf)
                add_provenance("skills", skill, "canonical_merge")
            else:
                p["skills"].append({
                    "name": skill,
                    "confidence": conf,
                    "sources": [src]
                })
                add_provenance("skills", skill, "canonical_merge")

    for p in profiles.values():
        score = 0.50

        if "recruiter_csv" in p["_sources"]:
            score += 0.30
        if "recruiter_notes" in p["_sources"]:
            score += 0.15
        if len(p["_sources"]) > 1:
            score += 0.05

        score -= min(p["_conflicts"] * 0.05, 0.15)

        if not p["phones"]:
            score -= 0.02
        if not p["headline"]:
            score -= 0.03
        if not p["experience"]:
            score -= 0.05

        p["overall_confidence"] = round(max(0.50, min(0.99, score)), 2)

        del p["_tracker"]
        del p["_last_source"]
        del p["_sources"]
        del p["_conflicts"]

    return list(profiles.values())
