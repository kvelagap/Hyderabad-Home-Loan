"""Lender side: checks, a points score with reasons, stress tests and a suggestion."""
from dataclasses import dataclass, replace
from .calculator import (SALARIED, UNDER_CONSTRUCTION, Buyer, Loan, Property, allowed_years, cash_needed,
                         counted_income, emi, emi_share, inr, monthly_debts, size_loan)
from .rules import Rules

YES, NO, PENDING = "Yes", "No", "Not checked"


@dataclass(frozen=True)
class Checks:
    identity: str = PENDING
    title: str = PENDING
    approvals: str = PENDING
    income_proof: str = PENDING
    down_payment_proof: str = PENDING
    write_off: bool = False
    late_payments: int = 0      # 30+ days late, last 12 months
    enquiries: int = 0          # last 6 months
    card_use: int = 20          # % of card limit used
    bounces: int = 0            # last 12 months


CHECK_LABELS = {
    "identity": "Identity and PAN match", "title": "Property title is clear",
    "approvals": "Building and layout approvals are in place", "income_proof": "Income is proved by documents",
    "down_payment_proof": "Down payment source is traced",
}

# The same checks, worded as things still to do.
TO_DO = {
    "identity": "match identity and PAN", "title": "confirm the property title", "approvals": "confirm building and layout approvals",
    "income_proof": "confirm income from documents", "down_payment_proof": "trace the down payment source",
}


def _slide(x, zero_at, full_at, points):
    """Points that move in a straight line between two values."""
    return round(points * min(1.0, max(0.0, (x - zero_at) / (full_at - zero_at))), 1)


def points(b: Buyer, p: Property, loan: Loan, amount: float, c: Checks, r: Rules):
    """Returns a list of (area, points, maximum, reason)."""
    share = emi_share(b, amount, loan, r)
    value = min(p.price, p.bank_value)
    ltv = amount / value if value else 1.0
    s = b.credit_score
    credit = 10 if s == 0 else 20 if s >= 800 else 17 if s >= 750 else 12 if s >= 700 else 6 if s >= 650 else 0
    faults = sum([c.late_payments > 0, c.enquiries > 4, c.card_use > 50, c.bounces > 2, c.write_off])
    credit += max(0, 5 - 2 * faults)
    history = "no credit history" if s == 0 else f"score {s}"
    stable = _slide(b.job_years, 0, 3, 10) + _slide(b.total_years, 0, 5, 10)
    prop = _slide(-ltv, -0.90, -0.60, 10) + (3 if c.approvals == YES else 0) + (0 if p.stage == UNDER_CONSTRUCTION else 2)
    own = 1 - amount / p.price if p.price else 0
    left = b.savings - cash_needed(p, amount, r)
    pay = emi(amount, loan.rate, allowed_years(b, loan, r))
    months = max(0.0, left) / pay if pay else 6
    reserve = _slide(own, 0.10, 0.25, 5) + _slide(months, 0, 6, 5)
    work = "job" if b.employment == SALARIED else "business"
    return [
        ("Repayment capacity", _slide(-share, -0.60, -0.30, 30), 30, f"All EMIs take {share:.0%} of counted income"),
        ("Credit history", credit, 25, f"{history[0].upper() + history[1:]}, {faults} warning sign{'s' * (faults != 1)}"),
        ("Income stability", round(stable, 1), 20, f"{b.job_years:g} years in this {work}, {b.total_years:g} in total"),
        ("Property", round(prop, 1), 15, f"Loan is {ltv:.0%} of accepted value; {p.stage.lower()}"),
        ("Own money and reserves", round(reserve, 1), 10, f"Pays {own:.0%} of the price, then has {months:.0f} EMIs left"),
    ]


def grade(total):
    return "A" if total >= 75 else "B" if total >= 60 else "C" if total >= 45 else "D"


def review(b: Buyer, p: Property, loan: Loan, requested: float, c: Checks, r: Rules):
    """Size the loan, score it, and suggest what a person should do next."""
    size = size_loan(b, p, loan, r)
    offer = min(size.amount, requested)
    stops, refer, pending = [], [], []
    if c.identity == NO: stops.append("Identity does not match")
    if c.title == NO: stops.append("Property title is not clear")
    if c.approvals == NO: stops.append("Building or layout approval is missing")
    if c.income_proof == NO: stops.append("Income is not proved by documents")
    if c.down_payment_proof == NO: stops.append("Down payment source is not traced")
    if c.write_off: stops.append("A past loan was written off")
    if 0 < b.credit_score < r.min_score: stops.append(f"Credit score {b.credit_score} is below {r.min_score}")
    if size.amount <= 0: stops.append("Income leaves no room for a new EMI")
    pending = [TO_DO[k] for k in TO_DO if getattr(c, k) == PENDING]
    if b.credit_score == 0: refer.append("No credit history, so bank statements need a closer look")
    elif r.min_score <= b.credit_score < r.good_score: refer.append(f"Credit score {b.credit_score} is below {r.good_score}")
    if c.late_payments: refer.append(f"{c.late_payments} late payment(s) in 12 months")
    if c.enquiries > 4: refer.append(f"{c.enquiries} loan enquiries in 6 months")
    if c.card_use > 50: refer.append(f"{c.card_use}% of the card limit is in use")
    if c.bounces > 2: refer.append(f"{c.bounces} bounced payments in 12 months")
    if b.employment == SALARIED:
        if b.job_years < 1: refer.append("Less than 1 year in the current job")
        if b.total_years < 2: refer.append("Less than 2 years of experience")
    elif b.total_years < 3: refer.append("Business is less than 3 years old")
    parts = points(b, p, loan, offer, c, r)
    total = round(sum(x[1] for x in parts), 1)
    g = grade(total)
    if g == "D": refer.append("Risk grade is D")
    gap = max(0.0, requested - size.amount)
    if stops: suggestion = "Decline"
    elif pending: suggestion = "Finish checks"
    elif refer: suggestion = "Refer to a senior"
    elif gap > 1000: suggestion = "Approve a lower amount"
    else: suggestion = "Approve"
    return {"size": size, "offer": offer, "gap": gap, "stops": stops, "refer": refer, "pending": pending,
            "parts": parts, "total": total, "grade": g, "suggestion": suggestion}


def stress(b: Buyer, p: Property, loan: Loan, amount: float, r: Rules):
    """The EMI is refitted to the higher rate; the loan amount stays the same."""
    def cut(x, k):
        return replace(x, net_monthly=x.net_monthly * k, co_net_monthly=x.co_net_monthly * k,
                       variable_monthly=x.variable_monthly * k, rent_monthly=x.rent_monthly * k)
    value = min(p.price, p.bank_value)
    years = allowed_years(b, loan, r)
    cases = [("Today", 1, 0, 1), ("Income falls 20%", .8, 0, 1), ("Rate rises 2%", 1, 2, 1),
             ("Property price falls 20%", 1, 0, .8), ("All three together", .8, 2, .8)]
    out = []
    for name, k, up, drop in cases:
        b2 = cut(b, k)
        pay = emi(amount, loan.rate + up, years)
        income = counted_income(b2, r)
        out.append({"case": name, "emi": pay, "share": (monthly_debts(b2, r) + pay) / income if income else float("inf"),
                    "left": income - monthly_debts(b2, r) - pay, "ltv": amount / (value * drop) if value else 0})
    return out


def buyer_message(result, requested):
    """Plain words for the buyer. Never includes the grade or the points."""
    s = result["size"]
    why = {"Income": "your income after existing EMIs", "Salary multiple": "your gross income",
           "Property": "the bank's value of the home", "Age": "your age at the end of the loan"}[s.limited_by]
    lines = [f"You asked for {inr(requested)}. The most this lender's rules support is {inr(s.amount)}.",
             f"That limit comes from {why}."]
    if result["gap"] > 1000:
        lines.append(f"You would need {inr(result['gap'])} more from your own money, or a lower-priced home.")
    if result["stops"]:
        lines.append("The application cannot go ahead yet: " + "; ".join(x[0].lower() + x[1:] for x in result["stops"]) + ".")
    if result["pending"]:
        lines.append("The lender still has to: " + "; ".join(result["pending"]) + ".")
    if result["refer"]:
        extra = [x for x in result["refer"] if "grade" not in x]
        if extra:
            lines.append("A senior officer will look at: " + "; ".join(x[0].lower() + x[1:] for x in extra) + ".")
    lines.append("This is a demonstration, not a loan offer.")
    return "\n\n".join(lines)
