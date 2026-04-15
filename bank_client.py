import os
from datetime import date, timedelta

from plaid.api import plaid_api
from plaid.configuration import Configuration
from plaid.model.transactions_get_request import TransactionsGetRequest
from plaid.api_client import ApiClient


def _get_client() -> plaid_api.PlaidApi:
    env_name = os.getenv("PLAID_ENV", "sandbox").lower()
    host = {
        "sandbox": "https://sandbox.plaid.com",
        "development": "https://development.plaid.com",
        "production": "https://production.plaid.com",
    }.get(env_name, "https://sandbox.plaid.com")

    configuration = Configuration(
        host=host,
        api_key={
            "clientId": os.getenv("PLAID_CLIENT_ID", ""),
            "secret": os.getenv("PLAID_SECRET", ""),
        },
    )
    return plaid_api.PlaidApi(ApiClient(configuration))


def plaid_is_configured() -> bool:
    return all(
        [
            os.getenv("PLAID_CLIENT_ID"),
            os.getenv("PLAID_SECRET"),
            os.getenv("PLAID_ACCESS_TOKEN"),
        ]
    )


def fetch_recent_transactions(days: int = 30) -> list[tuple]:
    if not plaid_is_configured():
        raise ValueError(
            "Plaid not configured. Set PLAID_CLIENT_ID, PLAID_SECRET, and PLAID_ACCESS_TOKEN."
        )

    client = _get_client()
    access_token = os.getenv("PLAID_ACCESS_TOKEN", "")

    end_date = date.today()
    start_date = end_date - timedelta(days=days)
    request = TransactionsGetRequest(
        access_token=access_token,
        start_date=start_date,
        end_date=end_date,
    )
    response = client.transactions_get(request)

    rows: list[tuple] = []
    for txn in response["transactions"]:
        merchant = txn.get("merchant_name") or txn.get("name") or "Unknown"
        category = (txn.get("personal_finance_category") or {}).get("primary", "Uncategorized")
        amount = float(txn["amount"])
        txn_id = txn["transaction_id"]
        rows.append((txn["date"], merchant, category, amount, "bank_sync", txn_id))
    return rows
