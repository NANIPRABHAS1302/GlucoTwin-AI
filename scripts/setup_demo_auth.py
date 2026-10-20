from pathlib import Path
import secrets
import sys

import pandas as pd
import streamlit_authenticator as stauth
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "cgm_readings.csv"
CONFIG = ROOT / ".streamlit" / "auth_config.yaml"

if not DATA.exists():
    sys.exit(f"Required dataset not found: {DATA}")

if CONFIG.exists():
    sys.exit(
        f"{CONFIG} already exists. Refusing to overwrite existing credentials."
    )

data = pd.read_csv(DATA, usecols=["patient_id"])
patient_ids = sorted(data["patient_id"].dropna().astype(str).unique())

if len(patient_ids) < 2:
    sys.exit("Need at least two distinct patient IDs for demo access mapping.")

# These are demo-only mappings, not verified real-world care relationships.
accounts = {
    "admin_demo": {
        "first_name": "Demo",
        "last_name": "Admin",
        "email": "admin-demo@example.invalid",
        "roles": ["admin"],
    },
    "doctor_demo": {
        "first_name": "Demo",
        "last_name": "Doctor",
        "email": "doctor-demo@example.invalid",
        "roles": ["doctor"],
        "assigned_patient_ids": patient_ids[:2],
    },
    "patient_demo": {
        "first_name": "Demo",
        "last_name": "Patient",
        "email": "patient-demo@example.invalid",
        "roles": ["patient"],
        "patient_id": patient_ids[0],
    },
    "user_demo": {
        "first_name": "Demo",
        "last_name": "User",
        "email": "user-demo@example.invalid",
        "roles": ["user"],
    },
}

credentials = {"usernames": {}}
issued_passwords = {}

for username, details in accounts.items():
    password = secrets.token_urlsafe(18)
    issued_passwords[username] = password

    credentials["usernames"][username] = {
        **details,
        "password": stauth.Hasher.hash(password),
        "failed_login_attempts": 0,
        "logged_in": False,
    }

config = {
    "cookie": {
        "name": "glucotwin_demo_session",
        "key": secrets.token_urlsafe(48),
        "expiry_days": 1,
    },
    "credentials": credentials,
    "pre-authorized": {"emails": []},
}

CONFIG.parent.mkdir(parents=True, exist_ok=True)
CONFIG.write_text(
    yaml.safe_dump(config, sort_keys=False),
    encoding="utf-8",
)

print("\nDemo credentials created. Save these passwords now; they are not stored in plaintext.")
for username, password in issued_passwords.items():
    print(f"{username}: {password}")

print("\nPrivate config:", CONFIG.relative_to(ROOT))
print("Password values in the config are hashes.")
print("Patient and doctor mappings are demo-only, not clinical assignments.")
