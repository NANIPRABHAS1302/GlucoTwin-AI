from pathlib import Path
import getpass
import secrets
import sys

import pandas as pd
import streamlit_authenticator as stauth
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "cgm_readings.csv"
CONFIG = ROOT / ".streamlit" / "auth_config.yaml"

if not DATA.exists():
    sys.exit("Dataset not found. No changes made.")

if not CONFIG.exists():
    sys.exit("Authentication config not found. No changes made.")

with CONFIG.open("r", encoding="utf-8") as f:
    config = yaml.safe_load(f)

if not isinstance(config, dict) or not config.get("credentials", {}).get("usernames"):
    sys.exit("Existing config is invalid. No changes made.")

accounts = config["credentials"]["usernames"]
required = ["admin_demo", "doctor_demo", "patient_demo", "user_demo"]

if not all(name in accounts for name in required):
    sys.exit("Expected demo accounts are missing. No changes made.")

new_hashes = {}

for username in required:
    while True:
        password = getpass.getpass(f"Enter NEW password for {username} (16+ characters): ")
        if len(password) < 16:
            print("Use at least 16 characters.")
            continue

        confirm = getpass.getpass("Confirm new password: ")
        if password != confirm:
            print("Passwords did not match. Try again.")
            continue

        new_hashes[username] = stauth.Hasher.hash(password)
        del password, confirm
        break

for username, password_hash in new_hashes.items():
    accounts[username]["password"] = password_hash
    accounts[username]["failed_login_attempts"] = 0
    accounts[username]["logged_in"] = False

config["cookie"]["key"] = secrets.token_urlsafe(48)
config["cookie"]["expiry_days"] = 1

# Write new configuration to a temporary file, then replace the old one.
temp_path = CONFIG.with_suffix(".yaml.tmp")
try:
    temp_path.write_text(
        yaml.safe_dump(config, sort_keys=False),
        encoding="utf-8",
    )
    temp_path.replace(CONFIG)
except Exception:
    if temp_path.exists():
        temp_path.unlink()
    raise

print("\nDemo credentials rotated successfully.")
print("All four passwords were stored as hashes.")
print("The cookie signing key was regenerated.")
print("Do not share passwords or the config file.")
