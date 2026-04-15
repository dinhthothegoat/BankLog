# Secure Spending Dashboard (Python)

Local-first spending tracker with:
- manual logging
- charts and totals
- optional Plaid transaction sync
- encrypted token vault using `Fernet`

## 1) Setup

```bash
cd spending_dashboard
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Generate your master key and place it in `.env`:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## 2) Run

```bash
streamlit run app.py
```

## 3) Secure bank connection (recommended pattern)

For real bank integration, do not store usernames/passwords. Use:
1. Bank OAuth flow (or Plaid Link UI) to obtain a token.
2. Save only the provider token in `.env` or encrypted vault.
3. Rotate/revoke tokens regularly.
4. Keep `.env` private and never commit it.

This starter supports Plaid by reading:
- `PLAID_CLIENT_ID`
- `PLAID_SECRET`
- `PLAID_ENV`
- `PLAID_ACCESS_TOKEN`

When set, click **Sync last 30 days** in the sidebar.

## Security Protocol Checklist

- Secrets loaded from environment variables (`.env`, excluded by `.gitignore`)
- Encrypted token storage (Fernet symmetric encryption)
- Parameterized SQL queries only
- Local SQLite database (no public cloud exposure by default)
- Unique `external_id` to prevent duplicate sync inserts

## Important Production Hardening

For production/internet-facing deployment, add:
- role-based auth (OIDC/Auth0/Clerk)
- HTTPS with trusted certs
- key management service (AWS KMS / Azure Key Vault / GCP KMS)
- encrypted database backups
- audit logging and alerting
- dependency and secret scanning in CI
