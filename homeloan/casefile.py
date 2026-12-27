"""The file that carries one case from the buyer app to the lender app."""
import json
from dataclasses import asdict, fields
from datetime import date
from .calculator import (FLAT, MUNICIPAL, PANCHAYAT, READY, RESALE, SALARIED, SELF_EMPLOYED, UNDER_CONSTRUCTION,
                         VILLA, Buyer, Loan, Property)

VERSION = 1
CHOICES = {"employment": {SALARIED, SELF_EMPLOYED}, "kind": {FLAT, VILLA},
           "stage": {READY, UNDER_CONSTRUCTION, RESALE}, "area_type": {MUNICIPAL, PANCHAYAT}}
MAX_BYTES = 100_000


class CaseFileError(ValueError):
    """Shown to the user as it is, so keep messages plain."""


def save_case(label, buyer, prop, loan, requested, consent):
    if not consent:
        raise CaseFileError("The buyer has not agreed to share this case.")
    return json.dumps({"file": "home-loan-case", "version": VERSION, "label": label[:60], "made_on": str(date.today()),
                       "consent": True, "requested": requested, "buyer": asdict(buyer), "property": asdict(prop),
                       "loan": asdict(loan)}, indent=2, ensure_ascii=False)


def _read(cls, data):
    if not isinstance(data, dict):
        raise CaseFileError("The case file is incomplete.")
    out = {}
    for f in fields(cls):
        if f.name not in data:
            raise CaseFileError(f"The case file is missing '{f.name}'.")
        v = data[f.name]
        if isinstance(f.default, str):
            if not isinstance(v, str) or (f.name in CHOICES and v not in CHOICES[f.name]):
                raise CaseFileError(f"The case file has an unexpected value for '{f.name}'.")
            v = v[:80]
        else:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1e10:
                raise CaseFileError(f"The case file has an unexpected number for '{f.name}'.")
            if isinstance(f.default, int):
                v = int(v) if f.name in ("age", "co_age", "credit_score", "years") else v
        out[f.name] = v
    return cls(**out)


def load_case(text):
    if len(text) > MAX_BYTES:
        raise CaseFileError("This file is too large to be a case file.")
    try:
        d = json.loads(text)
    except (ValueError, UnicodeDecodeError):
        raise CaseFileError("This is not a case file from the buyer app.") from None
    if not isinstance(d, dict) or d.get("file") != "home-loan-case":
        raise CaseFileError("This is not a case file from the buyer app.")
    if d.get("version") != VERSION:
        raise CaseFileError("This case file was made by a different version of the buyer app.")
    if d.get("consent") is not True:
        raise CaseFileError("The buyer has not agreed to share this case.")
    q = d.get("requested")
    if isinstance(q, bool) or not isinstance(q, (int, float)) or not 0 <= q <= 1e10:
        raise CaseFileError("The case file has an unexpected loan amount.")
    b, p, l = _read(Buyer, d.get("buyer")), _read(Property, d.get("property")), _read(Loan, d.get("loan"))
    if p.price <= 0 or not 18 <= b.age <= 80 or not 0 < l.rate <= 30 or not 1 <= l.years <= 40:
        raise CaseFileError("The case file has values outside the allowed range.")
    return {"label": str(d.get("label", "Case"))[:60], "requested": q, "buyer": b, "property": p, "loan": l}
