"""
validation.py
=============
KYC Data Validation Module
Handles all field-level validation for customer records.

Author: KYC System
Version: 1.0.0
"""

import re
from datetime import datetime, date


# ─────────────────────────────────────────────
#  NAME VALIDATION
# ─────────────────────────────────────────────

def validate_name(name: str) -> dict:
    """
    Validate customer full name.
    Rules:
      - Must not be empty
      - Only alphabets and spaces allowed
      - At least 2 characters long
    """
    result = {"valid": True, "error": None}

    if not name or str(name).strip() == "" or str(name).lower() == "nan":
        result["valid"] = False
        result["error"] = "Name is missing"
        return result

    name = str(name).strip()

    if len(name) < 2:
        result["valid"] = False
        result["error"] = "Name too short (minimum 2 characters)"
    elif not re.match(r"^[A-Za-z\s.'-]+$", name):
        result["valid"] = False
        result["error"] = "Name contains invalid characters"

    return result


# ─────────────────────────────────────────────
#  DATE OF BIRTH VALIDATION
# ─────────────────────────────────────────────

def validate_dob(dob: str) -> dict:
    """
    Validate date of birth.
    Rules:
      - Must be in YYYY-MM-DD format
      - Customer must be at least 18 years old
      - Cannot be a future date
    """
    result = {"valid": True, "error": None}

    if not dob or str(dob).strip() == "" or str(dob).lower() == "nan":
        result["valid"] = False
        result["error"] = "Date of birth is missing"
        return result

    try:
        dob_date = datetime.strptime(str(dob).strip(), "%Y-%m-%d").date()
        today = date.today()

        if dob_date > today:
            result["valid"] = False
            result["error"] = "Date of birth cannot be in the future"
        else:
            age = (today - dob_date).days // 365
            if age < 18:
                result["valid"] = False
                result["error"] = f"Customer is underage ({age} years)"
            elif age > 120:
                result["valid"] = False
                result["error"] = "Invalid date of birth (age > 120)"
    except ValueError:
        result["valid"] = False
        result["error"] = "Invalid date format (expected YYYY-MM-DD)"

    return result


# ─────────────────────────────────────────────
#  PAN NUMBER VALIDATION
# ─────────────────────────────────────────────

def validate_pan(pan: str) -> dict:
    """
    Validate Indian PAN (Permanent Account Number).
    Format: 5 letters + 4 digits + 1 letter (e.g., ABCDE1234F)
    """
    result = {"valid": True, "error": None}

    if not pan or str(pan).strip() == "" or str(pan).lower() == "nan":
        result["valid"] = False
        result["error"] = "PAN number is missing"
        return result

    pan = str(pan).strip().upper()

    if not re.match(r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$", pan):
        result["valid"] = False
        result["error"] = f"Invalid PAN format: '{pan}' (expected: ABCDE1234F)"

    return result


# ─────────────────────────────────────────────
#  AADHAAR NUMBER VALIDATION
# ─────────────────────────────────────────────

def validate_aadhaar(aadhaar: str) -> dict:
    """
    Validate Indian Aadhaar number.
    Rules:
      - Exactly 12 digits
      - Cannot start with 0 or 1
    """
    result = {"valid": True, "error": None}

    if not aadhaar or str(aadhaar).strip() == "" or str(aadhaar).lower() == "nan":
        result["valid"] = False
        result["error"] = "Aadhaar number is missing"
        return result

    aadhaar = str(aadhaar).strip().replace(" ", "")

    if not re.match(r"^[2-9]{1}[0-9]{11}$", aadhaar):
        if not aadhaar.isdigit():
            result["valid"] = False
            result["error"] = "Aadhaar must contain only digits"
        elif len(aadhaar) != 12:
            result["valid"] = False
            result["error"] = f"Aadhaar must be 12 digits (got {len(aadhaar)})"
        elif aadhaar[0] in ("0", "1"):
            result["valid"] = False
            result["error"] = "Aadhaar cannot start with 0 or 1"
        else:
            result["valid"] = False
            result["error"] = "Invalid Aadhaar number"

    return result


# ─────────────────────────────────────────────
#  EMAIL VALIDATION
# ─────────────────────────────────────────────

def validate_email(email: str) -> dict:
    """
    Validate email address using RFC 5322 simplified regex.
    """
    result = {"valid": True, "error": None}

    if not email or str(email).strip() == "" or str(email).lower() == "nan":
        result["valid"] = False
        result["error"] = "Email address is missing"
        return result

    email = str(email).strip()
    pattern = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"

    if not re.match(pattern, email):
        result["valid"] = False
        result["error"] = f"Invalid email format: '{email}'"

    return result


# ─────────────────────────────────────────────
#  MOBILE NUMBER VALIDATION
# ─────────────────────────────────────────────

def validate_mobile(mobile: str) -> dict:
    """
    Validate Indian mobile number.
    Rules:
      - 10 digits
      - Must start with 6, 7, 8, or 9
    """
    result = {"valid": True, "error": None}

    if not mobile or str(mobile).strip() == "" or str(mobile).lower() == "nan":
        result["valid"] = False
        result["error"] = "Mobile number is missing"
        return result

    mobile = str(mobile).strip().replace(" ", "").replace("-", "")

    # Remove country code prefix if present
    if mobile.startswith("+91"):
        mobile = mobile[3:]
    elif mobile.startswith("91") and len(mobile) == 12:
        mobile = mobile[2:]

    if not re.match(r"^[6-9][0-9]{9}$", mobile):
        if not mobile.isdigit():
            result["valid"] = False
            result["error"] = "Mobile number must contain only digits"
        elif len(mobile) != 10:
            result["valid"] = False
            result["error"] = f"Mobile must be 10 digits (got {len(mobile)})"
        else:
            result["valid"] = False
            result["error"] = "Mobile must start with 6, 7, 8, or 9"

    return result


# ─────────────────────────────────────────────
#  FULL RECORD VALIDATION
# ─────────────────────────────────────────────

def validate_customer_record(record: dict) -> dict:
    """
    Run all validations on a single customer record.
    Returns a consolidated validation report.
    """
    validations = {
        "name":    validate_name(record.get("full_name", "")),
        "dob":     validate_dob(record.get("dob", "")),
        "pan":     validate_pan(record.get("pan_number", "")),
        "aadhaar": validate_aadhaar(record.get("aadhaar_number", "")),
        "email":   validate_email(record.get("email", "")),
        "mobile":  validate_mobile(record.get("mobile", "")),
    }

    errors = {field: v["error"] for field, v in validations.items() if not v["valid"]}
    is_valid = len(errors) == 0

    return {
        "customer_id":  record.get("customer_id", "N/A"),
        "is_valid":     is_valid,
        "errors":       errors,
        "error_count":  len(errors),
        "validations":  validations,
    }
