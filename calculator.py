"""Loan sizing, cash needed, affordability and fixes. Plain functions, no screen code."""
from dataclasses import dataclass, replace
from .rules import (AFFORDABLE_CARPET_SQFT, AFFORDABLE_PRICE, CRORE, LAKH, Rules, ltv_cap)

FLAT, VILLA = "Flat", "Villa"
READY, UNDER_CONSTRUCTION, RESALE = "Ready, new", "Under construction", "Resale"
MUNICIPAL, PANCHAYAT = "Municipal (GHMC or municipality)", "Gram panchayat"
SALARIED, SELF_EMPLOYED = "Salaried", "Self-employed"


@dataclass(frozen=True)
class Buyer:
    employment: str = SALARIED
    age: int = 32
    gross_monthly: float = 185_000
    net_monthly: float = 150_000       # fixed take-home pay
    variable_monthly: float = 0        # average bonus or incentive after tax
    rent_monthly: float = 0
    existing_emi: float = 15_000
    card_dues: float = 0
    credit_score: int = 760            # 0 means no credit history
    savings: float = 45 * LAKH
    keep_aside: float = 5 * LAKH       # emergency money that must stay untouched
    job_years: float = 4
    total_years: float = 8             # total experience, or years in business
    co_net_monthly: float = 0
    co_gross_monthly: float = 0
    co_emi: float = 0
    co_age: int = 0


@dataclass(frozen=True)
class Property:
    kind: str = FLAT
    stage: str = RESALE
    locality: str = "Kondapur"
    area_type: str = MUNICIPAL
    price: float = 1 * CRORE
    bank_value: float = 95 * LAKH
    govt_value: float = 0              # 0 = not looked up yet
    carpet_sqft: float = 1250
    plot_sqyd: float = 0               # villas only


@dataclass(frozen=True)
class Loan:
    rate: float = 8.5
    years: int = 20


@dataclass(frozen=True)
class Sizing:
    amount: float
    limits: dict          # name -> rupees
    limited_by: str
    years: int
    emi: float


def emi(principal, rate, years):
    n, i = int(round(years * 12)), rate / 1200
    if principal <= 0 or n <= 0:
        return 0.0
    return principal / n if i == 0 else principal * i / (1 - (1 + i) ** -n)


def loan_for_emi(payment, rate, years):
    n, i = int(round(years * 12)), rate / 1200
    if payment <= 0 or n <= 0:
        return 0.0
    return payment * n if i == 0 else payment * (1 - (1 + i) ** -n) / i


def counted_income(b: Buyer, r: Rules):
    return (b.net_monthly + b.co_net_monthly + r.variable_counted * b.variable_monthly
            + r.rent_counted * b.rent_monthly)


def monthly_debts(b: Buyer, r: Rules):
    return b.existing_emi + b.co_emi + r.card_due_share * b.card_dues


def allowed_years(b: Buyer, loan: Loan, r: Rules):
    end = r.end_age_salaried if b.employment == SALARIED else r.end_age_self_employed
    oldest = max(b.age, b.co_age if b.co_net_monthly > 0 else 0)
    return max(0, min(loan.years, r.max_tenure_years, end - oldest))


def size_loan(b: Buyer, p: Property, loan: Loan, r: Rules, share=None) -> Sizing:
    """The loan is the smallest of the income, salary-multiple and property limits."""
    share = r.likely_share if share is None else share
    years = allowed_years(b, loan, r)
    room = share * counted_income(b, r) - monthly_debts(b, r)
    limits = {
        "Income": loan_for_emi(room, loan.rate, years),
        "Property": ltv_cap(min(p.price, p.bank_value)),
    }
    if b.employment == SALARIED:   # lenders use this shortcut for salaried buyers
        limits["Salary multiple"] = r.income_multiple * (b.gross_monthly + b.co_gross_monthly)
    name = min(limits, key=limits.get)
    amount = max(0.0, limits[name])
    if amount == 0 and years == 0:
        name = "Age"
    return Sizing(amount, limits, name, years, emi(amount, loan.rate, years))


def purchase_costs(p: Property, loan_amount: float, r: Rules) -> dict:
    """Costs on top of the price. Duty uses the higher of price and government value."""
    base = max(p.price, p.govt_value)
    if p.area_type == MUNICIPAL:
        duty = {"Stamp duty (5.5%)": 0.055 * base, "Transfer duty (1.5%)": 0.015 * base,
                "Registration fee (0.5%)": 0.005 * base, "Mutation fee (0.1%)": 0.001 * base}
    else:
        duty = {"Stamp duty (5.5%)": 0.055 * base, "Registration fee (2%)": 0.02 * base,
                "Mutation fee (0.1%)": max(800.0, 0.001 * base)}
    rate = gst_rate(p)
    if rate:
        duty[f"GST ({rate:.0%})"] = rate * p.price
    if loan_amount > 0:
        fee = min(max(r.processing_fee * loan_amount, r.processing_min), r.processing_max)
        duty["Bank processing fee with GST"] = fee * (1 + r.fee_gst)
    return duty


def gst_rate(p: Property) -> float:
    if p.stage != UNDER_CONSTRUCTION:
        return 0.0
    small = 0 < p.carpet_sqft <= AFFORDABLE_CARPET_SQFT and p.price <= AFFORDABLE_PRICE
    return 0.01 if small else 0.05


def cash_needed(p, loan_amount, r):
    return p.price - loan_amount + sum(purchase_costs(p, loan_amount, r).values())


def usable_cash(b: Buyer):
    return max(0.0, b.savings - b.keep_aside)


def emi_share(b, loan_amount, loan, r):
    income = counted_income(b, r)
    if income <= 0:
        return float("inf")
    return (monthly_debts(b, r) + emi(loan_amount, loan.rate, allowed_years(b, loan, r))) / income


def emi_verdict(share, r: Rules):
    if share <= r.comfort_share + 1e-9:
        return "Comfortable"
    return "Stretched" if share <= r.likely_share + 1e-9 else "Not affordable"


def loan_required(b: Buyer, p: Property, r: Rules):
    """Smallest loan that completes the purchase using all usable cash."""
    low, high = 0.0, p.price + sum(purchase_costs(p, p.price, r).values())
    if cash_needed(p, 0, r) <= usable_cash(b):
        return 0.0
    for _ in range(80):
        mid = (low + high) / 2
        low, high = (mid, high) if cash_needed(p, mid, r) > usable_cash(b) else (low, mid)
    return high


def scaled(p: Property, price: float) -> Property:
    """The same kind of home at another price, keeping bank and government value in proportion."""
    k = price / p.price if p.price else 1
    return replace(p, price=price, bank_value=p.bank_value * k, govt_value=p.govt_value * k)


def highest_price(b, p, loan, r, cap_emi=None):
    """Highest price that both income and cash can carry. cap_emi is the buyer's own EMI limit."""
    def workable(price):
        q = scaled(p, price)
        amount = size_loan(b, q, loan, r).amount
        if cap_emi is not None:
            amount = min(amount, loan_for_emi(cap_emi, loan.rate, allowed_years(b, loan, r)))
        return cash_needed(q, amount, r) <= usable_cash(b)
    low, high = 0.0, 100 * CRORE
    for _ in range(80):
        mid = (low + high) / 2
        low, high = (mid, high) if workable(mid) else (low, mid)
    return low


def fixes(b: Buyer, p: Property, loan: Loan, r: Rules):
    """What each change would do to the likely loan, tested one at a time."""
    now = size_loan(b, p, loan, r)
    tests = []
    if monthly_debts(b, r) > 0:
        tests.append(("Close all existing EMIs and card dues",
                      replace(b, existing_emi=0, co_emi=0, card_dues=0), p, loan))
    longest = allowed_years(b, replace(loan, years=r.max_tenure_years), r)
    if longest > now.years:
        tests.append((f"Take the longest loan allowed ({longest} years)", b, p, replace(loan, years=longest)))
    if b.co_net_monthly == 0:
        tests.append(("Add a co-applicant with ₹50,000 take-home pay",
                      replace(b, co_net_monthly=50_000, co_gross_monthly=60_000, co_age=b.age), p, loan))
    if p.bank_value < p.price:
        tests.append(("Bank values the home at the full price", b, replace(p, bank_value=p.price), loan))
    out = []
    for name, b2, p2, l2 in tests:
        s = size_loan(b2, p2, l2, r)
        out.append({"change": name, "loan": s.amount, "added": s.amount - now.amount, "limited_by": s.limited_by})
    return sorted(out, key=lambda x: -x["added"])


def valuation_table(b, p, loan, r, percents=(100, 95, 90, 85, 80)):
    rows = []
    for pc in percents:
        q = replace(p, bank_value=p.price * pc / 100)
        s = size_loan(b, q, loan, r)
        rows.append({"percent": pc, "value": q.bank_value, "loan": s.amount,
                     "cash": cash_needed(q, s.amount, r), "limited_by": s.limited_by})
    return rows


def villa_cost_estimate(plot_sqyd, land_rate, built_sqft, build_cost, age):
    """Land plus building worth today. Straight-line wear over 60 years, an assumption."""
    return plot_sqyd * land_rate + built_sqft * build_cost * max(0.0, 1 - age / 60)


def inr(x):
    """12345678 -> '₹1.23 crore'. Small amounts use Indian commas."""
    sign, x = ("-" if x < 0 else ""), abs(x)
    if round(x / LAKH, 1) >= 100:
        return f"{sign}₹{x / CRORE:.2f} crore"
    if x >= LAKH:
        return f"{sign}₹{x / LAKH:.1f} lakh"
    return sign + rupees(x)


def rupees(x):
    """185000 -> '₹1,85,000', for monthly amounts where every rupee matters."""
    s = f"{x:.0f}"
    head, tail = s[:-3], s[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return f"₹{','.join(parts + [tail])}"
