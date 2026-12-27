"""Buyer app. Run with: streamlit run buyer_app.py"""
import pandas as pd
import streamlit as st
from homeloan.calculator import *
from homeloan.casefile import save_case
from homeloan.documents import checklist
from homeloan.rules import LAKH, Rules
from homeloan.screen import lakh_input, limits_table, rules_table, rupee_input

st.set_page_config(page_title="Hyderabad Home Buyer Check", page_icon="🏠", layout="wide")
R = Rules()
side = st.sidebar

# ---------- Questions ----------
side.header("Your details")
side.caption("The example figures are invented. Replace them with your own.")
job = side.radio("Work", [SALARIED, SELF_EMPLOYED], horizontal=True)
age = side.number_input("Age", 18, 75, 32)
owner = job == SELF_EMPLOYED
net = rupee_input(side, "Income after tax each month" if owner else "Fixed take-home pay each month", 150_000, "net")
gross = rupee_input(side, "Income before tax each month" if owner else "Gross pay each month", 185_000, "gross",
                    "Before tax and deductions.")
debts = rupee_input(side, "Existing EMIs each month", 15_000, "debts")
savings = lakh_input(side, "Total savings for the home", 45 * LAKH, "savings")
aside = lakh_input(side, "Of that, keep aside for emergencies", 5 * LAKH, "aside")
has_score = side.checkbox("I have a credit score", True)
score = side.number_input("Credit score", 300, 900, 760) if has_score else 0

with side.expander("More about your income"):
    variable = rupee_input(st, "Average bonus or incentive each month", 0, "variable", "Half of this is counted.")
    rent = rupee_input(st, "Rent you receive each month", 0, "rent", "70% of this is counted.")
    cards = rupee_input(st, "Credit card dues carried forward", 0, "cards")
    job_years = st.number_input("Years in this job or business", 0.0, 50.0, 4.0, 0.5)
    total_years = st.number_input("Total years of work", 0.0, 60.0, 8.0, 0.5)
    co_net = co_gross = co_emi = co_age = 0
    if st.checkbox("Add a co-applicant"):
        co_net = rupee_input(st, "Co-applicant take-home pay", 50_000, "co_net")
        co_gross = rupee_input(st, "Co-applicant gross pay", 60_000, "co_gross")
        co_emi = rupee_input(st, "Co-applicant existing EMIs", 0, "co_emi")
        co_age = st.number_input("Co-applicant age", 18, 75, 32)

side.header("The home")
kind = side.radio("Type", [FLAT, VILLA], horizontal=True)
stage = side.selectbox("Stage", [RESALE, READY, UNDER_CONSTRUCTION])
locality = side.text_input("Locality in Hyderabad", "Kondapur", max_chars=60)
price = lakh_input(side, "Agreed price", (100 if kind == FLAT else 220) * LAKH, f"price_{kind}", minimum=1.0)
value_pc = side.slider("Bank values it at (% of price)", 60, 110, 95, help="Unknown until the bank's valuer visits. Try a few values.")
with side.expander("More about the home"):
    area = st.radio("Area", [MUNICIPAL, PANCHAYAT])
    govt = lakh_input(st, "Government value", 0, "govt", "Look it up on registration.telangana.gov.in. Leave 0 if unknown.")
    carpet = st.number_input("Carpet area (sq ft)", 100, 30_000, 1250 if kind == FLAT else 2600, key=f"carpet_{kind}")
    plot = st.number_input("Plot area (sq yards)", 0, 10_000, 200) if kind == VILLA else 0

side.header("The loan")
rate = side.number_input("Interest rate (% a year)", 5.0, 18.0, 8.5, 0.05)
years = side.slider("Years to repay", 5, 30, 20)
how = side.radio("EMI you are happy to pay", ["Percentage of pay", "Amount"], horizontal=True)
own_emi = (side.slider("New EMI as % of take-home pay", 10, 60, 40) / 100 * (net + co_net)
           if how == "Percentage of pay" else rupee_input(side, "New EMI each month", 60_000, "own_emi"))

b = Buyer(job, age, gross, net, variable, rent, debts, cards, score, savings, aside, job_years, total_years,
          co_net, co_gross, co_emi, co_age)
p = Property(kind, stage, locality or "Hyderabad", area, price, price * value_pc / 100, govt, carpet, plot)
loan = Loan(rate, years)

# ---------- Results ----------
size = size_loan(b, p, loan, R)
need = loan_required(b, p, R)
ok_loan = loan_for_emi(own_emi, rate, size.years)
short = max(0.0, cash_needed(p, size.amount, R) - usable_cash(b))
low = size_loan(b, p, loan, R, R.comfort_share).amount
high = size_loan(b, p, loan, R, R.max_share).amount

st.title("Can I buy this home?")
st.write(f"{kind} in {p.locality}, priced at {inr(price)}. These are estimates. Only a bank's sanction letter assures an amount.")

if 0 < score < R.min_score:
    st.error(f"**Work on your credit score first.** At {score}, a bank may refuse the loan, so treat the amounts below as a guide only.")
elif short > 1000:
    st.error(f"**Not yet.** You are about {inr(short)} short of the cash this home needs, even with the largest likely loan.")
elif need > ok_loan + 1000:
    st.warning(f"**Possible, but the EMI is higher than you want.** You need a loan of {inr(need)}, and the EMI you chose supports {inr(ok_loan)}.")
elif emi_share(b, need, loan, R) > R.comfort_share:
    st.warning(f"**Possible, but tight.** You need a loan of at least {inr(need)}. All your EMIs would then take "
               f"{emi_share(b, need, loan, R):.0%} of your income, and {R.comfort_share:.0%} or less is comfortable.")
elif need < 1000:
    st.success(f"**Yes, this home fits, and your savings cover it without a loan.** If you still want one, a bank may lend up to about {inr(size.amount)}.")
else:
    st.success(f"**Yes, this home fits your income and cash.** You need a loan of at least {inr(need)}, and a bank may lend up to about {inr(size.amount)}.")

c = st.columns(4)
c[0].metric("Likely loan", inr(size.amount), help="Total EMIs up to 50% of counted income, within the bank's property limit")
c[1].metric("EMI on that loan", inr(size.emi))
c[2].metric("Cash you need", inr(cash_needed(p, size.amount, R)))
c[3].metric("Highest price you can afford", inr(highest_price(b, p, loan, R, own_emi)),
            help="Uses your savings, the likely loan and the EMI you are happy to pay")
st.caption(f"Loan range: {inr(low)} cautious, {inr(size.amount)} likely, {inr(high)} at most. Repaid over {size.years} years."
           + (" Shortened so it ends by the lender's age limit." if size.years < years else ""))

t1, t2, t3, t4, t5, t6 = st.tabs(["Loan and how to raise it", "Cash needed", "What could go wrong", "Documents", "Send to lender", "Rules used"])

with t1:
    st.subheader("What limits your loan")
    st.write("The lowest of these sets your loan.")
    limits_table(size)
    st.subheader("What would raise it")
    rows = [{"Change": f["change"], "New loan": inr(f["loan"]), "Added": inr(f["added"]) if f["added"] > 1000 else "Nothing",
             "Then limited by": f["limited_by"]} for f in fixes(b, p, loan, R)]
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption("Each change is tested on its own. A longer loan lowers the EMI but costs more interest in total.")
    else:
        st.write("None of the changes tested here apply to you.")

with t2:
    st.subheader("Where the cash goes")
    costs = {"Down payment": p.price - size.amount, **purchase_costs(p, size.amount, R)}
    costs["Total"] = sum(costs.values())
    st.dataframe(pd.DataFrame([{"Item": k, "Amount": inr(v)} for k, v in costs.items()]), hide_index=True, width="stretch")
    st.write(f"You have {inr(usable_cash(b))} to use after keeping {inr(b.keep_aside)} aside.")
    if not govt:
        st.info("Government value is not entered. If it is higher than your price, registration will cost more. Values in Telangana were revised on 5 June 2026.")
    st.caption("Not included: brokerage, lawyer's fee, interiors, moving, maintenance deposit, and GST on extras.")

with t3:
    st.subheader("If the bank values the home lower")
    st.write("The seller's price stays the same, so you pay the difference.")
    st.dataframe(pd.DataFrame([{"Bank value": f"{inr(v['value'])} ({v['percent']}% of price)", "Likely loan": inr(v["loan"]),
                                "Cash you need": inr(v["cash"]), "Limited by": v["limited_by"]}
                               for v in valuation_table(b, p, loan, R)]), hide_index=True, width="stretch")
    if len({round(v["cash"]) for v in valuation_table(b, p, loan, R)}) == 1:
        st.caption("A lower value makes no difference here, because the property is not what limits your loan.")
    st.subheader("If interest rates rise")
    rows = []
    for up in (0, 1, 2):
        pay = emi(size.amount, rate + up, size.years)
        inc = counted_income(b, R)
        share = (monthly_debts(b, R) + pay) / inc if inc else 1
        rows.append({"Rate": f"{rate + up:.2f}%", "EMI": inr(pay), "All EMIs as % of income": f"{share:.0%}", "Verdict": emi_verdict(share, R)})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    if kind == VILLA:
        st.subheader("Is the villa price reasonable?")
        st.write("A valuer often adds land value to what the building is worth today. Enter local rates to compare.")
        v = st.columns(4)
        land = v[0].number_input("Land rate (₹ per sq yard)", 0, 1_000_000, 0, 1000)
        built = v[1].number_input("Built-up area (sq ft)", 0, 50_000, 3200, 50)
        cost = v[2].number_input("Building cost (₹ per sq ft)", 0, 20_000, 2500, 100, help="Our assumption. Ask a local builder.")
        old = v[3].number_input("Age of building (years)", 0, 60, 5)
        if land and plot:
            est = villa_cost_estimate(plot, land, built, cost, old)
            st.write(f"Estimate: **{inr(est)}**, against your price of {inr(price)}.")
        else:
            st.caption("Enter a land rate to see the estimate.")

with t4:
    st.write("This list fits the answers you gave. Banks may ask for more.")
    for group, items in checklist(b, p).items():
        st.subheader(group)
        for i in items:
            st.checkbox(i, key=f"doc_{group}_{i}")

with t5:
    st.subheader("Send this case to the lender app")
    st.write("This saves a small file with the figures you entered. Open it in the lender app to see the other side of the decision.")
    label = st.text_input("Case name", "My case", max_chars=60, help="Use a nickname, not your real name.")
    suggested = min(max(need, LAKH), size.amount) if size.amount else 0
    ask = st.number_input("Loan you will ask for (₹ lakh)", 0.0, 10_000.0, round(suggested / LAKH, 1), 1.0,
                          key=f"ask_{round(suggested)}") * LAKH
    share = emi_share(b, ask, loan, R)
    if ask and share != float("inf"):
        st.write(f"EMI: {inr(emi(ask, rate, size.years))}. All your EMIs would take {share:.0%} of counted income: **{emi_verdict(share, R).lower()}**.")
    agree = st.checkbox("I agree to share these figures with the lender app")
    if agree and ask > 0:
        st.download_button("Download case file", save_case(label or "My case", b, p, loan, ask, True), "home-loan-case.json",
                           "application/json", type="primary")
    else:
        st.caption("Tick the box, with a loan above zero, to download the file. Nothing is stored by this app.")

with t6:
    rules_table()
