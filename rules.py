"""Every rule the apps use, in one place.

kind = "official"   -> set by RBI or government
kind = "market"     -> commonly reported lender practice, not a published rule
kind = "assumption" -> our own starting point, change it freely
"""
from dataclasses import dataclass

LAKH = 100_000
CRORE = 10_000_000
CHECKED_ON = "27 December 2026"

RBI_URL = "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12824&Mode=0"
STAMP_URL = "https://www.urbanrise.in/blog/telangana-stamp-duty-and-registration-charges-calculator-2026"
GST_URL = "https://www.aaptaxlaw.com/gst-online/gst-on-flat-purchase-under-construction-ready-property.html"
MARKET_URL = "https://www.paisabazaar.com/sbi-bank/home-loan-eligibility/"
SBI_URL = "https://www.urbanmoney.com/home-loan/state-bank-of-india/interest-rate"

# Affordable-housing GST limits. Hyderabad counts as a metropolitan city.
AFFORDABLE_PRICE = 45 * LAKH
AFFORDABLE_CARPET_SQFT = 60 * 10.7639


@dataclass(frozen=True)
class Rules:
    """Settings a lender can change. The defaults are explained in RULE_NOTES."""
    comfort_share: float = 0.40      # total EMIs / counted take-home income
    likely_share: float = 0.50
    max_share: float = 0.55
    income_multiple: float = 72.0    # times gross monthly income
    max_tenure_years: int = 30
    end_age_salaried: int = 60
    end_age_self_employed: int = 70
    variable_counted: float = 0.50
    rent_counted: float = 0.70
    card_due_share: float = 0.05     # share of card dues treated as a monthly EMI
    min_score: int = 650
    good_score: int = 700
    processing_fee: float = 0.0035
    processing_min: float = 5_000
    processing_max: float = 15_000
    fee_gst: float = 0.18


RULE_NOTES = [
    ("Loan up to ₹30 lakh", "At most 90% of value", "official", "RBI", RBI_URL),
    ("Loan above ₹30 lakh, up to ₹75 lakh", "At most 80% of value", "official", "RBI", RBI_URL),
    ("Loan above ₹75 lakh", "At most 75% of value", "official", "RBI", RBI_URL),
    ("Registration, municipal area", "5.5% stamp + 1.5% transfer + 0.5% registration + 0.1% mutation", "official",
     "Telangana G.O.Ms.No.59, 2021, read on a secondary site", STAMP_URL),
    ("Registration, gram panchayat", "5.5% stamp + 2% registration + 0.1% mutation (minimum ₹800)", "official",
     "Telangana G.O.Ms.No.59, 2021, read on a secondary site", STAMP_URL),
    ("GST, under construction", "5%, or 1% if up to ₹45 lakh and 60 sq m carpet area", "official",
     "GST rates, read on a secondary site", GST_URL),
    ("GST, ready or resale home", "None once the completion certificate is issued", "official",
     "GST rates, read on a secondary site", GST_URL),
    ("EMI share of take-home pay", "50% likely, 55% maximum", "market", "Paisabazaar", MARKET_URL),
    ("Comfortable EMI share", "40%", "assumption", "Our starting point", ""),
    ("Loan against gross income", "72 times gross monthly income", "market", "Paisabazaar", MARKET_URL),
    ("Longest loan", "30 years, ending by age 60 (salaried) or 70 (self-employed)", "assumption", "Our starting point", ""),
    ("Income counted", "Fixed 100%, variable 50%, rent 70%", "assumption", "Our starting point", ""),
    ("Credit card dues", "5% of dues counted as a monthly EMI", "assumption", "Our starting point", ""),
    ("Processing fee", "0.35%, from ₹5,000 to ₹15,000, plus 18% GST", "market", "SBI salaried fee, read on Urban Money", SBI_URL),
    ("Risk points and grades", "30 / 25 / 20 / 15 / 10", "assumption", "Our starting point", ""),
]


def ltv_cap(value: float) -> float:
    """Largest loan RBI's slabs allow. The slab follows the LOAN amount, not the price."""
    return max(min(0.90 * value, 30 * LAKH), min(0.80 * value, 75 * LAKH), 0.75 * value)
