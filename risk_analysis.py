"""
risk_analysis.py
================
KYC Risk Analysis & Scoring Engine
Categorizes customers into Low / Medium / High risk tiers
and flags suspicious activity patterns.

Author: KYC System
Version: 1.0.0
"""

import pandas as pd
import numpy as np


# ─────────────────────────────────────────────
#  RISK THRESHOLDS  (easily tunable)
# ─────────────────────────────────────────────

THRESHOLDS = {
    "high_transaction_amount": 1_000_000,    # ₹10 Lakh
    "medium_transaction_amount": 100_000,     # ₹1 Lakh
    "high_income_ratio": 5.0,                 # transaction > 5× annual income
    "medium_income_ratio": 2.0,               # transaction > 2× annual income
}

# Risk score weights
SCORE_WEIGHTS = {
    "invalid_pan":           30,
    "invalid_aadhaar":       30,
    "missing_documents":     20,
    "high_transaction":      25,
    "medium_transaction":    10,
    "high_income_ratio":     25,
    "medium_income_ratio":   10,
    "duplicate_account":     35,
    "invalid_email":         10,
    "invalid_mobile":        10,
    "invalid_name":          15,
    "invalid_dob":           15,
}


# ─────────────────────────────────────────────
#  INDIVIDUAL RISK FACTOR CHECKS
# ─────────────────────────────────────────────

def check_transaction_risk(transaction_amount, annual_income) -> dict:
    """Assess risk based on transaction amount and income ratio."""
    flags = []
    score = 0

    try:
        txn = float(transaction_amount)
        income = float(annual_income)

        # Absolute transaction threshold
        if txn >= THRESHOLDS["high_transaction_amount"]:
            flags.append(f"Very high transaction (₹{txn:,.0f})")
            score += SCORE_WEIGHTS["high_transaction"]
        elif txn >= THRESHOLDS["medium_transaction_amount"]:
            flags.append(f"Elevated transaction (₹{txn:,.0f})")
            score += SCORE_WEIGHTS["medium_transaction"]

        # Income ratio check
        if income > 0:
            ratio = txn / income
            if ratio >= THRESHOLDS["high_income_ratio"]:
                flags.append(f"Transaction is {ratio:.1f}× annual income")
                score += SCORE_WEIGHTS["high_income_ratio"]
            elif ratio >= THRESHOLDS["medium_income_ratio"]:
                flags.append(f"Transaction is {ratio:.1f}× annual income")
                score += SCORE_WEIGHTS["medium_income_ratio"]
    except (ValueError, TypeError):
        flags.append("Could not parse transaction/income data")

    return {"score": score, "flags": flags}


def check_document_risk(documents_submitted: str) -> dict:
    """Check if mandatory documents are missing."""
    flags = []
    score = 0
    required_docs = {"PAN", "Aadhaar"}

    if not documents_submitted or str(documents_submitted).lower() == "nan":
        flags.append("No documents submitted")
        score += SCORE_WEIGHTS["missing_documents"]
        return {"score": score, "flags": flags}

    submitted = set(str(documents_submitted).strip().split(";"))
    missing = required_docs - submitted

    if missing:
        flags.append(f"Missing documents: {', '.join(sorted(missing))}")
        score += SCORE_WEIGHTS["missing_documents"]

    return {"score": score, "flags": flags}


def check_validation_risk(validation_result: dict) -> dict:
    """Convert field validation errors into risk scores."""
    flags = []
    score = 0
    errors = validation_result.get("errors", {})

    mapping = {
        "pan":     ("invalid_pan",     "Invalid PAN number"),
        "aadhaar": ("invalid_aadhaar", "Invalid Aadhaar number"),
        "email":   ("invalid_email",   "Invalid email address"),
        "mobile":  ("invalid_mobile",  "Invalid mobile number"),
        "name":    ("invalid_name",    "Invalid customer name"),
        "dob":     ("invalid_dob",     "Invalid date of birth"),
    }

    for field, (weight_key, label) in mapping.items():
        if field in errors:
            flags.append(f"{label}: {errors[field]}")
            score += SCORE_WEIGHTS[weight_key]

    return {"score": score, "flags": flags}


def check_duplicate_risk(customer_id: str, pan: str, aadhaar: str,
                          all_records: pd.DataFrame) -> dict:
    """Detect duplicate PAN or Aadhaar across the dataset."""
    flags = []
    score = 0

    if pan and str(pan).lower() != "nan" and len(str(pan)) > 3:
        pan_clean = str(pan).strip().upper()
        dup_pan = all_records[
            (all_records["pan_number"].str.upper().str.strip() == pan_clean) &
            (all_records["customer_id"] != customer_id)
        ]
        if not dup_pan.empty:
            dup_ids = dup_pan["customer_id"].tolist()
            flags.append(f"Duplicate PAN found in: {', '.join(map(str, dup_ids))}")
            score += SCORE_WEIGHTS["duplicate_account"]

    if aadhaar and str(aadhaar).lower() != "nan" and len(str(aadhaar)) > 3:
        aadhaar_clean = str(aadhaar).strip()
        dup_aad = all_records[
            (all_records["aadhaar_number"].astype(str).str.strip() == aadhaar_clean) &
            (all_records["customer_id"] != customer_id)
        ]
        if not dup_aad.empty:
            dup_ids = dup_aad["customer_id"].tolist()
            flags.append(f"Duplicate Aadhaar found in: {', '.join(map(str, dup_ids))}")
            score += SCORE_WEIGHTS["duplicate_account"]

    return {"score": score, "flags": flags}


# ─────────────────────────────────────────────
#  RISK TIER ASSIGNMENT
# ─────────────────────────────────────────────

def assign_risk_tier(total_score: int) -> str:
    """
    Map numeric risk score to a named tier.
      0–29   → Low Risk
      30–59  → Medium Risk
      60+    → High Risk
    """
    if total_score >= 60:
        return "High Risk"
    elif total_score >= 30:
        return "Medium Risk"
    else:
        return "Low Risk"


# ─────────────────────────────────────────────
#  PER-CUSTOMER RISK ANALYSIS
# ─────────────────────────────────────────────

def analyze_customer_risk(record: dict, validation_result: dict,
                           all_records: pd.DataFrame) -> dict:
    """
    Run all risk checks for one customer and return a complete
    risk profile including score, tier, and flag list.
    """
    total_score = 0
    all_flags = []

    # 1. Validation-based risk
    val_risk = check_validation_risk(validation_result)
    total_score += val_risk["score"]
    all_flags.extend(val_risk["flags"])

    # 2. Document completeness risk
    doc_risk = check_document_risk(record.get("documents_submitted", ""))
    total_score += doc_risk["score"]
    all_flags.extend(doc_risk["flags"])

    # 3. Transaction / income risk
    txn_risk = check_transaction_risk(
        record.get("transaction_amount", 0),
        record.get("annual_income", 1)
    )
    total_score += txn_risk["score"]
    all_flags.extend(txn_risk["flags"])

    # 4. Duplicate detection
    dup_risk = check_duplicate_risk(
        record.get("customer_id", ""),
        record.get("pan_number", ""),
        record.get("aadhaar_number", ""),
        all_records
    )
    total_score += dup_risk["score"]
    all_flags.extend(dup_risk["flags"])

    risk_tier = assign_risk_tier(total_score)
    is_suspicious = total_score >= 60 or len(all_flags) >= 3

    return {
        "customer_id":    record.get("customer_id", "N/A"),
        "risk_score":     min(total_score, 100),   # Cap at 100
        "risk_tier":      risk_tier,
        "flags":          all_flags,
        "flag_count":     len(all_flags),
        "is_suspicious":  is_suspicious,
    }


# ─────────────────────────────────────────────
#  BATCH ANALYSIS
# ─────────────────────────────────────────────

def analyze_all_customers(df: pd.DataFrame, validation_results: list) -> pd.DataFrame:
    """
    Analyse all customer records and return an enriched DataFrame
    with risk scores, tiers, and flags appended.
    """
    risk_rows = []

    for i, row in df.iterrows():
        record = row.to_dict()
        val_result = validation_results[i] if i < len(validation_results) else {}
        risk = analyze_customer_risk(record, val_result, df)
        risk_rows.append(risk)

    risk_df = pd.DataFrame(risk_rows)
    return risk_df


# ─────────────────────────────────────────────
#  PORTFOLIO-LEVEL STATISTICS
# ─────────────────────────────────────────────

def get_portfolio_stats(risk_df: pd.DataFrame, validation_results: list) -> dict:
    """Compute aggregate KYC statistics across the full dataset."""
    total = len(risk_df)
    high   = int((risk_df["risk_tier"] == "High Risk").sum())
    medium = int((risk_df["risk_tier"] == "Medium Risk").sum())
    low    = int((risk_df["risk_tier"] == "Low Risk").sum())
    suspicious = int(risk_df["is_suspicious"].sum())

    valid_count = sum(1 for v in validation_results if v.get("is_valid", False))
    invalid_count = total - valid_count

    avg_score = float(risk_df["risk_score"].mean()) if total > 0 else 0.0

    return {
        "total_customers":     total,
        "verified_customers":  valid_count,
        "invalid_records":     invalid_count,
        "high_risk":           high,
        "medium_risk":         medium,
        "low_risk":            low,
        "suspicious_count":    suspicious,
        "avg_risk_score":      round(avg_score, 1),
        "verification_rate":   round((valid_count / total * 100) if total else 0, 1),
    }
