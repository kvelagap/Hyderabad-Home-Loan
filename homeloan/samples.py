"""Invented cases for the lender app. No real person or property."""
from dataclasses import replace
from .calculator import (PANCHAYAT, RESALE, SELF_EMPLOYED, UNDER_CONSTRUCTION, VILLA, Buyer, Loan, Property)
from .risk import PENDING, YES, Checks
from .rules import LAKH

DONE = Checks(YES, YES, YES, YES, YES)


def samples():
    asha = Buyer()
    ravi = Buyer(age=41, gross_monthly=420_000, net_monthly=315_000, variable_monthly=30_000, existing_emi=42_000,
                 credit_score=735, savings=130 * LAKH, keep_aside=15 * LAKH, job_years=6, total_years=16)
    meera = Buyer(employment=SELF_EMPLOYED, age=36, gross_monthly=240_000, net_monthly=190_000, existing_emi=22_000,
                  credit_score=0, savings=48 * LAKH, keep_aside=6 * LAKH, job_years=2, total_years=2)
    villa = Property(VILLA, RESALE, "Tellapur", PANCHAYAT, 240 * LAKH, 210 * LAKH, 0, 2600, 220)
    new_flat = Property(stage=UNDER_CONSTRUCTION, locality="Kompally", price=85 * LAKH, bank_value=82 * LAKH, carpet_sqft=1050)
    return {
        "Asha: salaried, resale flat in Kondapur": {
            "label": "Asha (invented)", "requested": 67.8 * LAKH, "buyer": asha, "property": Property(), "loan": Loan(),
            "verified": asha, "bank_value": 95 * LAKH, "checks": DONE},
        "Ravi: salaried, villa in Tellapur valued low": {
            "label": "Ravi (invented)", "requested": 160 * LAKH, "buyer": ravi, "property": villa, "loan": Loan(8.7, 19),
            "verified": replace(ravi, existing_emi=58_000), "bank_value": 195 * LAKH, "checks": replace(DONE, enquiries=3)},
        "Meera: business owner with no credit history": {
            "label": "Meera (invented)", "requested": 55 * LAKH, "buyer": meera, "property": new_flat, "loan": Loan(9.0, 20),
            "verified": replace(meera, net_monthly=165_000), "bank_value": 82 * LAKH,
            "checks": replace(DONE, title=PENDING, bounces=1)},
    }
