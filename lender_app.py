"""Lender app. Run with: streamlit run lender_app.py"""
from dataclasses import replace
import pandas as pd
import streamlit as st
from homeloan.calculator import *
from homeloan.casefile import CaseFileError, load_case
from homeloan.risk import CHECK_LABELS, NO, PENDING, YES, Checks, buyer_message, review, stress
from homeloan.rules import Rules
from homeloan.samples import samples
from homeloan.screen import lakh_input, limits_table, rules_table, rupee_input

st.set_page_config(page_title="Hyderabad Home Loan Review", page_icon="🏦", layout="wide")
side = st.sidebar

# ---------- Choose a case ----------
side.header("Case")
source = side.radio("Open", ["Sample case", "File from the buyer app"])
if source == "Sample case":
    every = samples()
    name = side.selectbox("Sample", list(every))
    case, key = every[name], name
    side.caption("Samples are invented.")
else:
    up = side.file_uploader("Case file", type="json")
    if up is None:
        st.title("Home loan review")
        st.info("Choose the case file you downloaded from the buyer app, or open a sample case.")
        st.stop()
    try:
        case = load_case(up.getvalue().decode("utf-8"))
    except (CaseFileError, UnicodeDecodeError) as e:
        st.title("Home loan review")
        st.error(str(e) if isinstance(e, CaseFileError) else "This is not a case file from the buyer app.")
        st.stop()
    case.update(verified=case["buyer"], bank_value=case["property"].bank_value, checks=Checks())
    key = up.file_id

with side.expander("Lending rules"):
    st.caption("Change these to match a lender's policy.")
    likely = st.slider("EMIs up to this % of income", 30, 65, 50) / 100
    mult = st.slider("Times gross monthly income", 40, 90, 72)
    min_score = st.slider("Decline below credit score", 550, 750, 650, 10)
    good = st.slider("Refer below credit score", 600, 800, 700, 10)
    var = st.slider("Variable pay counted (%)", 0, 100, 50, 5) / 100
R = Rules(likely_share=likely, max_share=max(likely, .55), income_multiple=mult, min_score=min_score,
          good_score=max(good, min_score), variable_counted=var)

said, p0, loan, asked = case["buyer"], case["property"], case["loan"], case["requested"]
seen, ch = case["verified"], case["checks"]

st.title("Home loan review")
st.write(f"**{case['label']}** asks for {inr(asked)} to buy a {p0.stage.lower()} {p0.kind.lower()} in {p0.locality}, "
         f"priced at {inr(p0.price)}, over {loan.years} years at {loan.rate:g}%.")
top = st.container()
t1, t2, t3, t4, t5 = st.tabs(["Verify the case", "Loan limits and risk", "Stress tests", "Message to buyer", "Rules used"])

# ---------- Verify ----------
with t1:
    st.subheader("What the buyer said, and what you confirmed")
    st.write("Change the right-hand figures to what the documents show. The result above updates.")

    def row(label, declared, widget):
        a, m, z = st.columns([3, 2, 3], vertical_alignment="center")
        a.write(label)
        m.write(declared)
        new = widget(z)
        return new

    def money(label, field):
        return row(label + " (₹)", rupees(getattr(said, field)),
                   lambda z: rupee_input(z, label, getattr(seen, field), f"{key}_{field}", show="collapsed"))

    h = st.columns([3, 2, 3])
    h[1].caption("Buyer said")
    h[2].caption("You confirmed")
    owner = said.employment == SELF_EMPLOYED
    v = {"net_monthly": money("Monthly income after tax" if owner else "Fixed take-home pay", "net_monthly"),
         "gross_monthly": money("Monthly income before tax" if owner else "Gross pay", "gross_monthly"),
         "variable_monthly": money("Bonus or incentive each month", "variable_monthly")}
    if said.rent_monthly: v["rent_monthly"] = money("Rent received", "rent_monthly")
    v["existing_emi"] = money("Existing EMIs", "existing_emi")
    if said.card_dues: v["card_dues"] = money("Credit card dues", "card_dues")
    if said.co_net_monthly:
        v["co_net_monthly"] = money("Co-applicant take-home pay", "co_net_monthly")
        v["co_gross_monthly"] = money("Co-applicant gross pay", "co_gross_monthly")
        v["co_emi"] = money("Co-applicant EMIs", "co_emi")
    v["savings"] = row("Savings (₹ lakh)", inr(said.savings), lambda z: lakh_input(z, "Savings", seen.savings, f"{key}_sav", show="collapsed"))
    v["credit_score"] = row("Credit score (0 = no history)", str(said.credit_score) if said.credit_score else "No history",
                            lambda z: z.number_input("Credit score", 0, 900, seen.credit_score, key=f"{key}_score", label_visibility="collapsed"))
    v["job_years"] = row("Years in this job or business", f"{said.job_years:g}",
                         lambda z: z.number_input("Years in this job", 0.0, 60.0, float(seen.job_years), .5, key=f"{key}_job", label_visibility="collapsed"))
    v["total_years"] = row("Total years of work", f"{said.total_years:g}",
                           lambda z: z.number_input("Total years", 0.0, 60.0, float(seen.total_years), .5, key=f"{key}_tot", label_visibility="collapsed"))
    bank_value = row("Bank's value of the home (₹ lakh)", inr(p0.bank_value),
                     lambda z: lakh_input(z, "Valuer's report", case["bank_value"], f"{key}_val", show="collapsed"))
    if 0 < v["credit_score"] < 300:
        st.warning("Credit scores start at 300. Use 0 if there is no history.")

    st.subheader("Checks")
    cols = st.columns(2)
    done = {}
    for n, (f, text) in enumerate(CHECK_LABELS.items()):
        opts = [PENDING, YES, NO]
        done[f] = cols[n % 2].selectbox(text, opts, opts.index(getattr(ch, f)), key=f"{key}_{f}")
    st.subheader("Credit report and bank statement")
    q = st.columns(5, vertical_alignment="bottom")
    done["late_payments"] = q[0].number_input("Payments 30+ days late, 12 months", 0, 50, ch.late_payments, key=f"{key}_late")
    done["enquiries"] = q[1].number_input("Loan enquiries, 6 months", 0, 50, ch.enquiries, key=f"{key}_enq")
    done["card_use"] = q[2].number_input("Card limit used (%)", 0, 150, ch.card_use, key=f"{key}_use")
    done["bounces"] = q[3].number_input("Bounced payments, 12 months", 0, 50, ch.bounces, key=f"{key}_bounce")
    done["write_off"] = q[4].checkbox("Past loan written off", ch.write_off, key=f"{key}_wo")

b = replace(seen, **v)
p = replace(p0, bank_value=bank_value)
checks = Checks(**done)
res = review(b, p, loan, asked, checks, R)
before = size_loan(said, p0, loan, R)

# ---------- Result ----------
with top:
    box = {"Approve": st.success, "Approve a lower amount": st.warning, "Decline": st.error}.get(res["suggestion"], st.info)
    reason = {"Approve": "The request is within every limit and all checks are complete.",
              "Approve a lower amount": f"The rules support {inr(res['size'].amount)}, which is {inr(res['gap'])} less than asked.",
              "Decline": "; ".join(res["stops"]) + ".",
              "Refer to a senior": "; ".join(res["refer"]) + ".",
              "Finish checks": "Still to do: " + "; ".join(res["pending"]) + "."}[res["suggestion"]]
    box(f"**Suggestion: {res['suggestion'].lower()}.** {reason} A person makes the final decision.")
    c = st.columns(4)
    change = res["size"].amount - before.amount
    c[0].metric("Most the rules support", inr(res["size"].amount),
                f"{inr(change)} after checks" if abs(change) > 1000 else None, help="Compared with the buyer's own figures")
    c[1].metric("Asked for", inr(asked))
    c[2].metric("Risk grade", f"{res['grade']}  ({res['total']:.0f}/100)", help="A from 75, B from 60, C from 45, D below")
    c[3].metric("Loan against value", f"{res['offer'] / min(p.price, p.bank_value):.0%}" if min(p.price, p.bank_value) > 0 else "Not known")
    if res["gap"] > 1000 and res["suggestion"] not in ("Approve a lower amount",):
        st.caption(f"The request is also {inr(res['gap'])} above what the rules support.")

with t2:
    st.subheader("What limits the loan")
    limits_table(res["size"])
    st.subheader("Why this grade")
    st.dataframe(pd.DataFrame([{"Area": a, "Points": f"{g:g} of {m}", "Strength": 100 * g / m, "Reason": w} for a, g, m, w in res["parts"]]),
                 hide_index=True, width="stretch",
                 column_config={"Strength": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d%%")})
    st.caption(f"Scored on a loan of {inr(res['offer'])}. The points are our assumption, not a bank's model or a chance of default. "
               "Religion, caste, gender, marital status and neighbourhood make-up are never used.")
    if res["refer"]:
        st.subheader("Points for a senior to look at")
        for x in res["refer"]:
            st.write("- " + x)

with t3:
    st.subheader("Can the buyer still repay if things get worse?")
    st.dataframe(pd.DataFrame([{"Case": s["case"], "EMI": inr(s["emi"]), "All EMIs as % of income": f"{s['share']:.0%}" if s["share"] < 10 else "No income",
                                "Income left after EMIs": inr(s["left"]), "Loan against value": f"{s['ltv']:.0%}"}
                               for s in stress(b, p, loan, res["offer"], R)]), hide_index=True, width="stretch")
    st.caption("A loan above 100% of value means selling the home would not clear it.")

with t4:
    st.write("Plain reasons the buyer can act on. The risk grade is left out on purpose.")
    with st.container(border=True):
        st.markdown(buyer_message(res, asked))

with t5:
    rules_table()
