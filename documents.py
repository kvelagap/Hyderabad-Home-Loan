"""Document lists. Only the rows that fit this buyer and this home are returned."""
from .calculator import RESALE, SALARIED, UNDER_CONSTRUCTION, VILLA


def checklist(b, p):
    out = {"You": ["PAN card", "Aadhaar, passport, voter ID or driving licence", "Current address proof",
                   "Bank statements, 6 to 12 months", "Proof of where the down payment comes from"]}
    if b.existing_emi or b.co_emi or b.card_dues:
        out["You"].append("Statements for existing loans and cards")
    if b.co_net_monthly:
        out["You"].append("The same papers for your co-applicant")
    out["Your income"] = (
        ["Salary slips, 3 to 6 months", "Income tax returns and Form 16 (or its current version), 2 years", "Employer ID and appointment letter"]
        if b.employment == SALARIED else
        ["Income tax returns with computation, 3 years", "Balance sheet and profit and loss account, 3 years",
         "GST registration and returns, 12 months", "Business registration and bank statements"])
    if b.rent_monthly:
        out["Your income"].append("Rent agreement and matching bank credits")
    out["The home"] = ["Agreement for sale or draft sale deed", "Title deed and earlier link documents",
                       "Encumbrance certificate, ideally 30 years", "Approved building plan and layout approval",
                       "Latest property tax receipt"]
    if p.stage == RESALE:
        out["The home"] += ["Seller's registered sale deed", "Occupancy certificate", "Society no-dues certificate",
                            "Seller's loan closure letter, if there was a loan"]
    else:
        out["The home"] += ["Telangana RERA registration", "Allotment letter and builder agreement",
                            "Builder's no-objection certificate"]
        out["The home"].append("Building permission and payment schedule" if p.stage == UNDER_CONSTRUCTION
                               else "Occupancy certificate")
    if p.kind == VILLA:
        out["Extra for a villa"] = ["Plot survey sketch and boundaries", "Land conversion order, if the land was agricultural",
                                    "HMDA or DTCP layout approval", "Check that floors built match the approved plan",
                                    "Check for lake buffer zones and road widening"]
    return out
