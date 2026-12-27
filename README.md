# Hyderabad home loan apps

Two Python apps that show the same home purchase from both sides.

- **Buyer app:** can I buy this flat or villa, what loan is likely, how much cash do I need, and what would raise the loan?
- **Lender app:** do the documents support the case, how much can be lent, how risky is it, and why?

Both use one shared calculator, so they can never disagree. The buyer saves a case file, and the lender app opens it.

![Buyer app](pictures/buyer.png)
![Lender app](pictures/lender.png)

> A portfolio demonstration. All sample people are invented. It is not a loan offer or financial advice.

## Start the apps

1. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/). On Windows, tick **Add Python to PATH**.
2. Unzip this folder.
3. Double-click the starter file for your computer:

| App | Windows | Mac |
|---|---|---|
| Buyer | `start_buyer_windows.bat` | `start_buyer_mac.command` |
| Lender | `start_lender_windows.bat` | `start_lender_mac.command` |

The first start needs the internet and takes a few minutes. The app then opens in your browser. Close the black window to stop it.

On a Mac, if it is blocked, open Terminal, type `bash ` with a space, drag the starter file in, and press Enter.

## Try one case from both sides

1. In the buyer app, enter a flat or villa.
2. Open **Send to lender**, tick the box and download the case file.
3. In the lender app, choose **File from the buyer app** and open that file.
4. Lower the confirmed pay or the bank's value, and watch the loan and reasons change.

## What each file does

| File | Purpose |
|---|---|
| `homeloan/rules.py` | Every rule, with its source. Start here. |
| `homeloan/calculator.py` | EMI, loan limits, costs, highest price and fixes |
| `homeloan/risk.py` | Lender checks, points, stress tests and the buyer message |
| `homeloan/casefile.py` | Saves and safely reads the case file |
| `homeloan/documents.py` | Document lists |
| `buyer_app.py`, `lender_app.py` | The screens |
| `tests/` | Automatic checks of the calculations |

To run the checks: `pip install -r requirements-dev.txt`, then `python -m pytest`.

## How the loan is worked out

The likely loan is the smallest of these:

1. **Income:** 50% of counted take-home income, minus existing EMIs, turned into a loan.
2. **Salary multiple:** 72 times gross monthly pay, for salaried buyers.
3. **Property:** the RBI limit on the lower of price and bank value. It is 90% for loans up to ₹30 lakh, 80% up to ₹75 lakh and 75% above.

## Known limits

- The risk points are assumptions. They are not a bank's model or a chance of default.
- Telangana duty and GST rates were read on secondary websites, not the government orders themselves.
- Government value and bank value are typed in, not looked up.
- The app does not check title, approvals or credit reports.

## Learn from this project

1. Change a number in `rules.py`, restart the app and see what moves.
2. Read `emi` and `size_loan` in `calculator.py`, then check one case in Excel using `PMT`.
3. Add one test to `tests/test_homeloan.py`.

Free lessons: [Streamlit: get started](https://docs.streamlit.io/get-started), [Kaggle Learn](https://www.kaggle.com/learn) for Python, pandas and SQL.

## Put it online

[Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud) hosts apps for free from a GitHub repository. Deploy the same repository twice, once with `buyer_app.py` and once with `lender_app.py`. Keep it to invented cases: real applicants bring privacy and lending rules.
