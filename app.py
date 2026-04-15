import os
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

import bank_client
import db
from security import SecurityManager, load_master_key


load_dotenv()


def bootstrap_env_from_streamlit_secrets() -> None:
    # Streamlit Community Cloud exposes secrets via st.secrets, not local .env.
    for key in [
        "APP_MASTER_KEY",
        "PLAID_CLIENT_ID",
        "PLAID_SECRET",
        "PLAID_ENV",
        "PLAID_ACCESS_TOKEN",
    ]:
        if key in st.secrets and not os.getenv(key):
            os.environ[key] = str(st.secrets[key])


bootstrap_env_from_streamlit_secrets()
st.set_page_config(page_title="Secure Spending Dashboard", layout="wide")
st.title("Secure Spending Dashboard")
st.caption("Local-first tracking with encrypted secrets and optional secure bank sync.")


try:
    security = SecurityManager(load_master_key())
except ValueError as exc:
    st.error(str(exc))
    st.stop()


conn = db.get_connection()
db.init_db(conn)

with st.sidebar:
    st.subheader("Bank Sync")
    st.write("Use OAuth/Link with your bank provider. Do not enter bank passwords in this app.")
    if bank_client.plaid_is_configured():
        if st.button("Sync last 30 days"):
            try:
                rows = bank_client.fetch_recent_transactions(30)
                db.add_many_transactions(conn, rows)
                st.success(f"Synced {len(rows)} transactions.")
            except Exception as exc:
                st.error(f"Sync failed: {exc}")
    else:
        st.info("Plaid not configured yet. Add credentials to `.env` (local) or Streamlit Secrets (cloud).")

    st.subheader("Token Vault (Encrypted)")
    token_input = st.text_input("Optional token to encrypt/store", type="password")
    if st.button("Save token securely"):
        if token_input:
            encrypted = security.encrypt(token_input)
            db.upsert_secret(conn, "bank_token", encrypted)
            st.success("Token encrypted and saved.")
        else:
            st.warning("Enter a token first.")


left, right = st.columns([1, 2], gap="large")

with left:
    st.subheader("Add Spending")
    with st.form("add_txn_form", clear_on_submit=True):
        txn_date = st.date_input("Date", value=date.today())
        merchant = st.text_input("Merchant")
        category = st.selectbox(
            "Category",
            ["Food", "Transport", "Bills", "Shopping", "Entertainment", "Health", "Other"],
        )
        amount = st.number_input("Amount", min_value=0.01, step=0.01)
        submitted = st.form_submit_button("Save")

        if submitted:
            if not merchant.strip():
                st.error("Merchant is required.")
            else:
                db.add_transaction(conn, txn_date, merchant, category, amount)
                st.success("Transaction saved.")


with right:
    st.subheader("Dashboard")
    data = db.get_all_transactions(conn)
    if data.empty:
        st.info("No transactions yet. Add one from the form.")
    else:
        data["txn_date"] = pd.to_datetime(data["txn_date"])
        total = data["amount"].sum()
        month_total = data[data["txn_date"].dt.month == pd.Timestamp.today().month]["amount"].sum()

        c1, c2 = st.columns(2)
        c1.metric("Total Spending", f"${total:,.2f}")
        c2.metric("This Month", f"${month_total:,.2f}")

        by_category = data.groupby("category", as_index=False)["amount"].sum()
        fig_pie = px.pie(by_category, names="category", values="amount", title="Spending by Category")
        st.plotly_chart(fig_pie, use_container_width=True)

        by_day = data.groupby("txn_date", as_index=False)["amount"].sum().sort_values("txn_date")
        fig_line = px.line(by_day, x="txn_date", y="amount", title="Daily Spending")
        st.plotly_chart(fig_line, use_container_width=True)

        st.dataframe(data.sort_values("txn_date", ascending=False), use_container_width=True)
