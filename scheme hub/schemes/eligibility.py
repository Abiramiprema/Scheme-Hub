from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from .scheme_registry import Scheme


@dataclass(frozen=True, slots=True)
class Applicant:
    name: str
    age: int
    gender: str
    state: str
    category: str
    family_income: Decimal
    occupation: str
    employment_status: str
    is_student: bool
    education_level: str
    has_disability: bool
    residence: str
    land_holding_acres: Decimal | None = None


def _norm_str(v: str) -> str:
    return v.strip().lower()


def is_eligible(applicant: Applicant, scheme: Scheme) -> tuple[bool, list[str]]:
    """
    Returns (eligible, reasons_if_not).

    Eligibility rules supported (optional):
    - min_age, max_age (int)
    - gender (set[str])  e.g. {"female"}
    - state (set[str])   e.g. {"tamil nadu", "kerala"}
    - category (set[str])
    - is_student (bool)
    - occupation (set[str])
    - employment_status (set[str])
    - max_family_income (Decimal/int/float)
    - max_land_holding_acres (Decimal/int/float)
    - education_level (set[str])
    - has_disability (bool)
    - is_rural (bool)  (derived from residence=“rural”/“urban”/“unknown”)
    """
    rules: dict[str, Any] = scheme.eligibility or {}
    reasons: list[str] = []

    if "min_age" in rules and applicant.age < int(rules["min_age"]):
        reasons.append(f"Minimum age is {int(rules['min_age'])}.")
    if "max_age" in rules and applicant.age > int(rules["max_age"]):
        reasons.append(f"Maximum age is {int(rules['max_age'])}.")

    if "is_student" in rules and bool(applicant.is_student) is not bool(rules["is_student"]):
        reasons.append("Only applicable for students." if rules["is_student"] else "Not applicable for students.")

    if "gender" in rules:
        allowed = {_norm_str(x) for x in (rules["gender"] or set())}
        if _norm_str(applicant.gender) not in allowed:
            reasons.append("Gender criteria not met.")

    if "state" in rules:
        allowed = {_norm_str(x) for x in (rules["state"] or set())}
        if _norm_str(applicant.state) not in allowed:
            reasons.append("State criteria not met.")

    if "category" in rules:
        allowed = {_norm_str(x) for x in (rules["category"] or set())}
        if _norm_str(applicant.category) not in allowed:
            reasons.append("Category criteria not met.")

    if "occupation" in rules:
        allowed = {_norm_str(x) for x in (rules["occupation"] or set())}
        if _norm_str(applicant.occupation) not in allowed:
            reasons.append("Occupation criteria not met.")

    if "employment_status" in rules:
        allowed = {_norm_str(x) for x in (rules["employment_status"] or set())}
        if _norm_str(applicant.employment_status) not in allowed:
            reasons.append("Employment status criteria not met.")

    if "max_family_income" in rules:
        max_income = Decimal(str(rules["max_family_income"]))
        if applicant.family_income > max_income:
            reasons.append(f"Family income must be ≤ {max_income}.")

    if "max_land_holding_acres" in rules:
        max_land = Decimal(str(rules["max_land_holding_acres"]))
        if applicant.land_holding_acres is None:
            reasons.append("Land holding details required.")
        elif applicant.land_holding_acres > max_land:
            reasons.append(f"Land holding must be ≤ {max_land} acres.")

    if "education_level" in rules:
        allowed = {_norm_str(x) for x in (rules["education_level"] or set())}
        if _norm_str(applicant.education_level) not in allowed:
            reasons.append("Education level criteria not met.")

    if "has_disability" in rules:
        expected = bool(rules["has_disability"])
        if bool(applicant.has_disability) is not expected:
            reasons.append("Disability criteria not met.")

    if "is_rural" in rules:
        expected_rural = bool(rules["is_rural"])
        if applicant.residence == "unknown":
            reasons.append("Residence details required.")
        else:
            applicant_rural = applicant.residence == "rural"
            if applicant_rural is not expected_rural:
                reasons.append("Residence criteria not met.")

    return (len(reasons) == 0), reasons


def _rule_passes(applicant: Applicant, key: str, value: Any) -> tuple[bool, str]:
    """
    Evaluates a single eligibility rule and returns (passed, human_label).
    Used for match scoring shown on the results page.
    """
    if key == "min_age":
        passed = applicant.age >= int(value)
        return passed, f"Age >= {int(value)}"
    if key == "max_age":
        passed = applicant.age <= int(value)
        return passed, f"Age <= {int(value)}"
    if key == "is_student":
        expected = bool(value)
        passed = bool(applicant.is_student) is expected
        return passed, "Student eligibility"
    if key == "gender":
        allowed = {_norm_str(x) for x in (value or set())}
        passed = _norm_str(applicant.gender) in allowed
        return passed, f"Gender in {sorted(allowed)}"
    if key == "state":
        allowed = {_norm_str(x) for x in (value or set())}
        passed = _norm_str(applicant.state) in allowed
        return passed, f"State in {sorted(allowed)}"
    if key == "category":
        allowed = {_norm_str(x) for x in (value or set())}
        passed = _norm_str(applicant.category) in allowed
        return passed, f"Category in {sorted(allowed)}"
    if key == "occupation":
        allowed = {_norm_str(x) for x in (value or set())}
        passed = _norm_str(applicant.occupation) in allowed
        return passed, f"Occupation in {sorted(allowed)}"
    if key == "employment_status":
        allowed = {_norm_str(x) for x in (value or set())}
        passed = _norm_str(applicant.employment_status) in allowed
        return passed, f"Employment in {sorted(allowed)}"
    if key == "max_family_income":
        max_income = Decimal(str(value))
        passed = applicant.family_income <= max_income
        return passed, f"Income <= {max_income}"
    if key == "max_land_holding_acres":
        max_land = Decimal(str(value))
        if applicant.land_holding_acres is None:
            return False, f"Land holding <= {max_land} acres (required)"
        passed = applicant.land_holding_acres <= max_land
        return passed, f"Land holding <= {max_land} acres"
    if key == "education_level":
        allowed = {_norm_str(x) for x in (value or set())}
        passed = _norm_str(applicant.education_level) in allowed
        return passed, f"Education in {sorted(allowed)}"
    if key == "has_disability":
        expected = bool(value)
        passed = bool(applicant.has_disability) is expected
        return passed, "Disability criterion"
    if key == "is_rural":
        expected_rural = bool(value)
        if applicant.residence == "unknown":
            return False, "Residence (rural/urban) required"
        passed = (applicant.residence == "rural") is expected_rural
        return passed, f"Residence is {'rural' if expected_rural else 'urban'}"

    # Unknown/unhandled rule keys are not scored.
    return False, key


def eligible_schemes(
    applicant: Applicant, schemes: list[Scheme]
) -> tuple[list[dict[str, object]], dict[str, list[str]]]:
    """
    Returns:
      - eligible list with match score and criteria
      - rejected mapping slug -> reasons
    """
    eligible: list[dict[str, object]] = []
    rejected: dict[str, list[str]] = {}
    for s in schemes:
        eligible_bool, reasons = is_eligible(applicant, s)
        if eligible_bool:
            matched: list[str] = []
            rules = s.eligibility or {}
            for key, value in rules.items():
                pass_rule, label = _rule_passes(applicant, key, value)
                if pass_rule:
                    matched.append(label)
            eligible.append(
                {"scheme": s, "score": len(matched), "matched_criteria": matched}
            )
        else:
            rejected[s.slug] = reasons

    return eligible, rejected

