"""Small display helpers shared by both apps."""
import pandas as pd
import streamlit as st
from .calculator import inr
from .rules import CHECKED_ON, RULE_NOTES

KIND = {"official": "Official rule", "market": "Common practice", "assumption": "Our assumption"}


def limits_table(size):
    names = {"Income": "What income supports", "Salary multiple": "What gross salary supports",
             "Property": "What the property supports"}
    rows = [{"Limit": names[k], "Largest loan": inr(max(0, v)), "": "← sets the loan" if k == size.limited_by else ""}
            for k, v in sorted(size.limits.items(), key=lambda kv: kv[1])]
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def rules_table():
    st.write(f"Last checked on {CHECKED_ON}. Rates and rules change, so confirm them before any real decision.")
    df = pd.DataFrame([{"Rule": a, "Setting": b, "Type": KIND[k], "Where it comes from": s, "Link": u or None}
                       for a, b, k, s, u in RULE_NOTES])
    st.dataframe(df, hide_index=True, width="stretch", height=35 * (len(df) + 1) + 3,
                 column_config={"Link": st.column_config.LinkColumn(display_text="Open")})


def lakh_input(where, label, value, key, help=None, minimum=0.0, show="visible"):
    """Ask for a large amount in lakh and return rupees."""
    return where.number_input(f"{label} (₹ lakh)", min_value=minimum, max_value=10_000.0, value=float(value) / 1e5,
                              step=1.0, format="%.1f", key=key, help=help, label_visibility=show) * 1e5


def rupee_input(where, label, value, key, help=None, show="visible"):
    return where.number_input(f"{label} (₹)", min_value=0, max_value=100_000_000, value=int(value), step=5_000,
                              key=key, help=help, label_visibility=show)
