from typing import List, Dict, Any

from utils import (
    format_e164,
    format_canonical_skill,
    format_iso3166
)


def get_nested_value(profile, path):
    """
    Small helper to fetch values using simple paths.
    """

    if path == "emails[0]":
        return profile["emails"][0] if profile["emails"] else None

    if path == "phones[0]":
        return profile["phones"][0] if profile["phones"] else None

    if path == "skills[].name":
        return [s["name"] for s in profile["skills"]]

    if "." in path:
        parent, child = path.split(".", 1)
        return profile.get(parent, {}).get(child)

    return profile.get(path)


def project_canonical_to_spec(
    canonical_profiles: List[Dict[str, Any]],
    config: Dict[str, Any]
):

    results = []

    include_confidence = config.get(
        "include_confidence",
        True
    )

    on_missing = config.get(
        "on_missing",
        "null"
    )

    for profile in canonical_profiles:

        output = {}

        skip_record = False

        for field in config["fields"]:

            output_name = field["path"]

            source_path = field.get(
                "from",
                output_name
            )

            value = get_nested_value(
                profile,
                source_path
            )

            ################################################
            # Runtime normalization
            ################################################

            normalize = field.get("normalize")

            if normalize == "E164" and value:

                value = format_e164(value)

            elif normalize == "canonical" and value:

                if isinstance(value, list):

                    value = [
                        format_canonical_skill(v)
                        for v in value
                    ]

                else:

                    value = format_canonical_skill(value)

            elif normalize == "ISO3166" and value:

                value = format_iso3166(value)

            ################################################
            # Missing value handling
            ################################################

            if value in (None, "", [], {}):

                if field.get("required", False):

                    if on_missing == "error":

                        raise ValueError(
                            f"Missing required field : {output_name}"
                        )

                    elif on_missing == "omit":

                        skip_record = True
                        break

                value = None

            output[output_name] = value

        if skip_record:
            continue

        ################################################
        # Optional confidence
        ################################################

        if include_confidence:

            output["overall_confidence"] = profile[
                "overall_confidence"
            ]

            output["provenance"] = profile[
                "provenance"
            ]

        results.append(output)

    return results