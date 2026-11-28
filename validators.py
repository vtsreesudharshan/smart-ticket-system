"""Input validation. Returns (clean_data, errors) so the API can reply with 400 + details."""
import re

CATEGORIES = ["Technical Issue", "Billing", "Account Access", "Feature Request", "General Query"]
PRIORITIES = ["Low", "Medium", "High"]
STATUSES = ["Open", "In Progress", "Resolved"]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _str(data, key):
    val = data.get(key)
    return val.strip() if isinstance(val, str) else None


def validate_create(data):
    errors, clean = {}, {}
    if not isinstance(data, dict):
        return None, {"body": "JSON object expected"}

    name = _str(data, "customer_name")
    if not name or not (2 <= len(name) <= 80):
        errors["customer_name"] = "Name is required (2-80 characters)."
    clean["customer_name"] = name

    email = _str(data, "email")
    if not email or not EMAIL_RE.match(email) or len(email) > 120:
        errors["email"] = "A valid email address is required."
    clean["email"] = email

    title = _str(data, "title")
    if not title or not (5 <= len(title) <= 120):
        errors["title"] = "Title is required (5-120 characters)."
    clean["title"] = title

    desc = _str(data, "description")
    if not desc or not (10 <= len(desc) <= 2000):
        errors["description"] = "Description is required (10-2000 characters)."
    clean["description"] = desc
    return clean, errors


def validate_update(data):
    """PUT/PATCH: any subset of editable fields. Lets agents fix wrong AI predictions."""
    errors, clean = {}, {}
    if not isinstance(data, dict) or not data:
        return None, {"body": "Provide at least one field to update."}

    enums = {"status": STATUSES, "category": CATEGORIES, "priority": PRIORITIES}
    for field, allowed in enums.items():
        if field in data:
            if data[field] not in allowed:
                errors[field] = f"Must be one of: {', '.join(allowed)}."
            else:
                clean[field] = data[field]

    for field, lo, hi in (("title", 5, 120), ("description", 10, 2000)):
        if field in data:
            val = _str(data, field)
            if not val or not (lo <= len(val) <= hi):
                errors[field] = f"{field.title()} must be {lo}-{hi} characters."
            else:
                clean[field] = val

    unknown = set(data) - set(enums) - {"title", "description"}
    if unknown:
        errors["unknown_fields"] = f"Cannot update: {', '.join(sorted(unknown))}"
    if not clean and not errors:
        errors["body"] = "No valid fields supplied."
    return clean, errors
