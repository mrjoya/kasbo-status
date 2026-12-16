# Kasbo status

Uptime checks for Kasbo (every 5 minutes, GitHub Actions) and the status page at https://mrjoya.github.io/kasbo-status/.
Alerts go to the Telegram monitor bot. Services: `services.json`. Logic: `check.py` (tests: `check_test.py`).
Private checks (connector lag, backups, control room) live in the private Kasbo repo (`ops-watch.yml`).
