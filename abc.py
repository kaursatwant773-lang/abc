"""
Streamlit app: Asset Allocation Advisor
File: asset_allocation_streamlit.py

Description:
A simple interactive Streamlit application that recommends an asset allocation across
multiple asset classes based on the user's age group, risk tolerance, and investment amount.

Features:
- Input: Age, Risk profile, Investment amount, Investment horizon (years)
- Uses predefined allocation matrices for combinations of age groups and risk categories
- Shows allocation table, pie chart, and bar chart
- Shows suggested ETFs/examples for each asset class (editable)
- Allows exporting the recommended allocation as CSV
- Contains instructions for publishing to GitHub

Requirements (put in requirements.txt):
streamlit
pandas
numpy
plotly

Run locally:
$ pip install -r requirements.txt
$ streamlit run asset_allocation_streamlit.py

Add to GitHub: create a repo, add this file and requirements.txt, then push.

"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from io import BytesIO

st.set_page_config(page_title="Asset Allocation Advisor", layout="wide")

# ----------------------
# Helper data & functions
# ----------------------
AGE_GROUPS = ["<30", "30-45", "46-60", ">60"]
RISK_LEVELS = ["Conservative", "Balanced", "Growth", "Aggressive"]
ASSET_CLASSES = ["Cash", "Government Bonds", "Corporate Bonds", "Equities (Large-cap)",
                 "Equities (Small/Mid)", "Real Estate", "Commodities", "Gold", "Crypto"]

# Predefined allocation matrix (rows: age groups, cols: risk levels) -> dict of allocations
# Values are percentages and must sum to 100 for each (age_group, risk_level) pair.
# These are illustrative allocations — tweak to your needs or to follow a specific model.
BASE_ALLOCATIONS = {
    "<30": {
        "Conservative": {"Cash": 8, "Government Bonds": 45, "Corporate Bonds": 20, "Equities (Large-cap)": 20, "Equities (Small/Mid)": 4, "Real Estate": 2, "Commodities": 0, "Gold": 0, "Crypto": 1},
        "Balanced":     {"Cash": 5, "Government Bonds": 35, "Corporate Bonds": 15, "Equities (Large-cap)": 30, "Equities (Small/Mid)": 8, "Real Estate": 5, "Commodities": 1, "Gold": 0, "Crypto": 1},
        "Growth":       {"Cash": 3, "Government Bonds": 20, "Corporate Bonds": 10, "Equities (Large-cap)": 45, "Equities (Small/Mid)": 12, "Real Estate": 6, "Commodities": 2, "Gold": 1, "Crypto": 1},
        "Aggressive":   {"Cash": 2, "Government Bonds": 10, "Corporate Bonds": 5,  "Equities (Large-cap)": 55, "Equities (Small/Mid)": 20, "Real Estate": 5, "Commodities": 1, "Gold": 1, "Crypto": 0}
    },
    "30-45": {
        "Conservative": {"Cash": 10, "Government Bonds": 50, "Corporate Bonds": 20, "Equities (Large-cap)": 12, "Equities (Small/Mid)": 3, "Real Estate": 2, "Commodities": 1, "Gold": 1, "Crypto": 0},
        "Balanced":     {"Cash": 6, "Government Bonds": 40, "Corporate Bonds": 18, "Equities (Large-cap)": 24, "Equities (Small/Mid)": 6, "Real Estate": 4, "Commodities": 1, "Gold": 1, "Crypto": 0},
        "Growth":       {"Cash": 4, "Government Bonds": 25, "Corporate Bonds": 12, "Equities (Large-cap)": 40, "Equities (Small/Mid)": 12, "Real Estate": 5, "Commodities": 1, "Gold": 1, "Crypto": 0},
        "Aggressive":   {"Cash": 2, "Government Bonds": 12, "Corporate Bonds": 6,  "Equities (Large-cap)": 50, "Equities (Small/Mid)": 16, "Real Estate": 6, "Commodities": 1, "Gold": 1, "Crypto": 0}
    },
    "46-60": {
        "Conservative": {"Cash": 12, "Government Bonds": 55, "Corporate Bonds": 20, "Equities (Large-cap)": 6,  "Equities (Small/Mid)": 1, "Real Estate": 3, "Commodities": 1, "Gold": 1, "Crypto": 0},
        "Balanced":     {"Cash": 8, "Government Bonds": 45, "Corporate Bonds": 20, "Equities (Large-cap)": 16, "Equities (Small/Mid)": 5, "Real Estate": 4, "Commodities": 1, "Gold": 1, "Crypto": 0},
        "Growth":       {"Cash": 6, "Government Bonds": 30, "Corporate Bonds": 18, "Equities (Large-cap)": 30, "Equities (Small/Mid)": 9, "Real Estate": 5, "Commodities": 1, "Gold": 1, "Crypto": 0},
        "Aggressive":   {"Cash": 4, "Government Bonds": 18, "Corporate Bonds": 12, "Equities (Large-cap)": 40, "Equities (Small/Mid)": 20, "Real Estate": 4, "Commodities": 1, "Gold": 1, "Crypto": 0}
    },
    ">60": {
        "Conservative": {"Cash": 20, "Government Bonds": 60, "Corporate Bonds": 12, "Equities (Large-cap)": 4,  "Equities (Small/Mid)": 0, "Real Estate": 3, "Commodities": 0, "Gold": 1, "Crypto": 0},
        "Balanced":     {"Cash": 12, "Government Bonds": 55, "Corporate Bonds": 15, "Equities (Large-cap)": 10, "Equities (Small/Mid)": 1, "Real Estate": 5, "Commodities": 1, "Gold": 1, "Crypto": 0},
        "Growth":       {"Cash": 8, "Government Bonds": 40, "Corporate Bonds": 18, "Equities (Large-cap)": 20, "Equities (Small/Mid)": 6, "Real Estate": 5, "Commodities": 1, "Gold": 1, "Crypto": 0},
        "Aggressive":   {"Cash": 6, "Government Bonds": 30, "Corporate Bonds": 12, "Equities (Large-cap)": 30, "Equities (Small/Mid)": 16, "Real Estate": 4, "Commodities": 1, "Gold": 1, "Crypto": 0}
    }
}

SAMPLE_ETFS = {
    "Cash": ["Money Market Funds"],
    "Government Bonds": ["10y Govt Bond ETF"],
    "Corporate Bonds": ["Aggregate Corporate Bond ETF"],
    "Equities (Large-cap)": ["S&P 500 ETF", "Nifty 50 ETF"],
    "Equities (Small/Mid)": ["Small-cap ETF"],
    "Real Estate": ["REIT ETF"],
    "Commodities": ["Broad Commodities ETF"],
    "Gold": ["Gold ETF"],
    "Crypto": ["Bitcoin/ETH via exchange-traded product or crypto exchange (high risk)"]
}


def get_age_group(age: int) -> str:
    if age < 30:
        return "<30"
    elif age <= 45:
        return "30-45"
    elif age <= 60:
        return "46-60"
    else:
        return ">60"


def fetch_allocation(age: int, risk: str) -> pd.Series:
    """Return allocation percentages as a pandas Series for the chosen age and risk."""
    age_group = get_age_group(age)
    alloc = BASE_ALLOCATIONS.get(age_group, {}).get(risk)
    if alloc is None:
        # fallback: balanced middle ground
        alloc = BASE_ALLOCATIONS["30-45"]["Balanced"]
    # Ensure all asset classes present and sum to 100
    s = pd.Series({k: float(alloc.get(k, 0.0)) for k in ASSET_CLASSES})
    # Normalize small rounding errors
    total = s.sum()
    if not np.isclose(total, 100.0):
        if total == 0:
            return s
        s = s / total * 100
    return s.round(2)


def apply_personal_adjustments(allocation: pd.Series, horizon_years: int, preferences: dict) -> pd.Series:
    """Apply simple, conservative personal adjustments.
    - If horizon is short (<3 years): increase Cash by 5 and reduce Equities proportionally
    - If user dislikes Crypto/Commodities, set to zero and re-normalize
    Preferences is a dict like {'no_crypto': True}
    """
    s = allocation.copy()
    if horizon_years < 3:
        reduce_pct = min(s.loc[["Equities (Large-cap)", "Equities (Small/Mid)"]].sum(), 10)
        if reduce_pct > 0:
            s.loc["Cash"] += 5
            # reduce equities proportionally
            equities_total = s.loc[["Equities (Large-cap)", "Equities (Small/Mid)"]].sum()
            if equities_total > 0:
                s.loc[["Equities (Large-cap)", "Equities (Small/Mid)"]] = (
                    s.loc[["Equities (Large-cap)", "Equities (Small/Mid)"]] / equities_total
                ) * max(0, equities_total - 5)
    if preferences.get("no_crypto"):
        s.loc["Crypto"] = 0
    if preferences.get("no_commodities"):
        s.loc["Commodities"] = 0
    # Re-normalize to 100
    total = s.sum()
    if total <= 0:
        return s
    s = s / total * 100
    return s.round(2)


def allocation_to_positions(allocation_pct: pd.Series, invest_amount: float) -> pd.DataFrame:
    df = pd.DataFrame()
    df["Asset Class"] = allocation_pct.index
    df["Percent"] = allocation_pct.values
    df["Amount (in currency)"] = (df["Percent"] / 100.0) * invest_amount
    return df


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")

# ----------------------
# Streamlit page layout
# ----------------------
st.title("🔎 Asset Allocation Advisor — Streamlit")
st.write("Interactive demo that suggests a diversified allocation across asset classes based on age, risk tolerance, and investment horizon.")

# Sidebar inputs
with st.sidebar.form(key="inputs"):
    st.header("Your profile")
    age = st.number_input("Age", min_value=16, max_value=100, value=30)
    risk = st.selectbox("Risk tolerance", RISK_LEVELS, index=1)
    invest_amount = st.number_input("Total investable amount (in your currency)", min_value=0.0, value=100000.0, step=1000.0, format="%.2f")
    horizon = st.slider("Investment horizon (years)", 0, 40, 10)
    no_crypto = st.checkbox("Exclude Crypto from allocation", value=False)
    no_commodities = st.checkbox("Exclude Commodities from allocation", value=False)

    submitted = st.form_submit_button("Get recommendation")

if not submitted:
    st.info("Enter your details in the left panel and click 'Get recommendation' to see the suggested allocation.")
    st.stop()

# Compute allocation
base_alloc = fetch_allocation(age, risk)
prefs = {"no_crypto": bool(no_crypto), "no_commodities": bool(no_commodities)}
adjusted_alloc = apply_personal_adjustments(base_alloc, horizon, prefs)
positions = allocation_to_positions(adjusted_alloc, invest_amount)

# Main display
col1, col2 = st.columns([2, 1])
with col1:
    st.subheader("Recommended allocation")
    st.dataframe(positions.style.format({"Percent": "{:.2f}%", "Amount (in currency)": "{:.2f}"}))

    st.markdown("**Suggested ETFs / Vehicles (examples):**")
    for asset in ASSET_CLASSES:
        etfs = SAMPLE_ETFS.get(asset, [])
        if len(etfs) > 0:
            st.write(f"- **{asset}**: {', '.join(etfs)}")

with col2:
    st.subheader("Allocation visualization")
    fig = px.pie(names=positions["Asset Class"], values=positions["Percent"], title="Allocation (%)")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Allocation bar chart")
    fig2 = px.bar(positions, x="Asset Class", y="Percent", title="Allocation by Asset Class", text_auto='.2f')
    fig2.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig2, use_container_width=True)

# Download CSV
csv_bytes = to_csv_bytes(positions)
st.download_button(label="Download allocation as CSV", data=csv_bytes, file_name="asset_allocation.csv", mime="text/csv")

# Simple notes & disclaimers
st.markdown("---")
st.caption("This app provides educational suggestions only. Not financial advice. Consider consulting a registered financial advisor before making investment decisions.")

# Footer: show raw numbers and offer customization code snippet
with st.expander("Show raw allocation percentages"):
    st.write(adjusted_alloc)

with st.expander("Customize allocation matrix"):
    st.write("You can modify BASE_ALLOCATIONS at the top of the file to change the default allocations used by the app.")

# Provide a minimal README text for GitHub
readme = """
# Asset Allocation Advisor (Streamlit)

This repository contains a Streamlit app (`asset_allocation_streamlit.py`) that suggests an asset allocation
based on age groups and risk tolerance.

## Run locally
```
pip install -r requirements.txt
streamlit run asset_allocation_streamlit.py
```

## Notes
- The allocation matrix is illustrative and should be adapted to your investment philosophy or local market conditions.
- This is educational only and not financial advice.
"""

st.download_button(label="Download README (text)", data=readme.encode("utf-8"), file_name="README.txt", mime="text/plain")

# End of app

