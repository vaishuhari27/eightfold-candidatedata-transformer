import hashlib
import re


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(email):
    """
    Very small sanity check - not a full RFC validator, just enough
    to reject obvious garbage before it ends up in output.
    """
    if not email:
        return False
    return bool(EMAIL_RE.match(email.strip()))


def is_valid_phone_digits(digits):
    """
    A phone number, once stripped to digits, should be a plausible
    length. Anything outside this range is almost certainly garbage
    (e.g. "abc", a partial number, a SSN-like string, etc).
    """
    return 7 <= len(digits) <= 15


def format_e164(phone: str):
    """
    Basic E.164 phone normalization.

    Returns None (instead of a malformed string like "+91abc") when the
    input doesn't contain a plausible phone number.
    """

    if not phone:
        return None

    phone = str(phone).strip()

    # Drop common extension markers and anything after them
    # ("+91 98765 43210 ext. 4", "98765-43210 x4")
    phone = re.split(r"(?i)\s*(ext\.?|x)\s*\d*$", phone)[0]

    had_plus = phone.strip().startswith("+")
    digits = re.sub(r"\D", "", phone)

    if not digits:
        return None

    if not is_valid_phone_digits(digits):
        # Not enough (or too many) digits to be a real phone number -
        # safer to drop it than to emit something misleading.
        return None

    if had_plus:
        # Caller already supplied a country code.
        return "+" + digits

    # Indian mobile/landline numbers are commonly given as bare 10 digits.
    if len(digits) == 10:
        return "+91" + digits

    # 11 digits starting with a 0 -> domestic trunk prefix, drop it and
    # assume India (matches the rest of this dataset).
    if len(digits) == 11 and digits.startswith("0"):
        return "+91" + digits[1:]

    # Already includes a country code of some kind (11-15 digits) -
    # pass through as-is rather than guessing.
    if 11 <= len(digits) <= 15:
        return "+" + digits

    return None


def format_canonical_skill(skill: str):
    """
    Converts skill aliases into canonical names.
    """

    if not skill:
        return None

    taxonomy = {

        "python": "Python",
        "python3": "Python",

        "java script": "JavaScript",
        "javascript": "JavaScript",
        "js": "JavaScript",

        "react": "React",
        "reactjs": "React",
        "react.js": "React",

        "nodejs": "Node.js",
        "node.js": "Node.js",

        "golang": "Go",
        "go": "Go",

        "devops": "DevOps"
    }

    return taxonomy.get(skill.strip().lower(), skill.strip())


def format_iso3166(country: str):
    """
    Converts country names into ISO-3166 alpha-2 codes.

    Unrecognized countries are passed through uppercased rather than
    silently fabricated, so they're easy to spot in output ("ATLANTIS").
    """

    if not country:
        return None

    mapping = {

        "india": "IN",

        "usa": "US",
        "united states": "US",

        "uk": "GB",
        "united kingdom": "GB",

        "canada": "CA",

        "france": "FR",

        "germany": "DE"

    }

    return mapping.get(
        country.strip().lower(),
        country.strip().upper()
    )


def normalize_name_key(name: str):
    """
    Loose normalization used only for matching fallback - lowercase,
    collapse whitespace, drop punctuation. Not used for display.
    """
    if not name:
        return None
    cleaned = re.sub(r"[^a-z0-9\s]", "", name.strip().lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or None


def generate_candidate_id(identifier: str):
    """
    Generates deterministic candidate ID using SHA-256.
    """

    if not identifier:
        identifier = "unknown"

    digest = hashlib.sha256(
        identifier.encode()
    ).hexdigest()[:10]

    return f"cand_{digest}"
