# Deployment candidate

This version targets a single Render web service with a paid persistent disk. Do not use ephemeral storage for SQLite. Confirm current hosting costs and settings before provisioning. No service has been created.

## Local Windows setup

Extract to a new folder. Back up your original project and database. To preserve existing data, copy your own `instance/pennywise.sqlite` into the new project's `instance/` folder while both apps are stopped. Never upload it to GitHub. Existing accounts remain GBP; new accounts select one fixed currency. Legacy column names ending in `_pence` now represent minor units of that account's currency.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest
python run.py
```

## Render

1. Push the clean project to a private GitHub repository. Verify no secrets or database files are tracked.
2. Create a Render Blueprint from that repository using render.yaml. Review the paid plan and disk before approving.
3. Confirm HTTPS, generated SECRET_KEY, DATABASE_PATH and trusted proxy configuration. Only enable TRUST_PROXY behind a trusted proxy that overwrites forwarded headers.
4. Deploy, check /health, register a disposable test account, test transactions, budget, charts and login/logout on mobile and desktop.
5. Restart the service and confirm test data persists. Configure encrypted offsite SQLite backups using the SQLite backup API and test restoration. Do not scale to multiple instances with this database design.

## Remaining release gates

This is a deployment candidate, not a security certification. Before accepting real users, implement password recovery, account deletion/export, privacy notices and retention policies; review dependencies for vulnerabilities, verify proxy rate limiting and HTTPS, and test accessibility and browser behavior. Chart.js and fonts still use external CDNs. Payday planning, pagination, locale-specific input and user time zones remain future work. Amount inputs use a dot decimal separator and optional correctly grouped commas. Currency list uses Babel CLDR current tender data, not a guarantee of every ISO code or historical currency. No exchange conversion or multiple wallets. Existing future transactions remain in history but are excluded from current reports.
