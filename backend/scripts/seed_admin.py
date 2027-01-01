#!/usr/bin/env python3
"""Create the first admin user's profile + subscription in DynamoDB.

Usage:
  python seed_admin.py admin@example.com
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "layers" / "common" / "python"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "functions" / "agent"))

import os
os.environ.setdefault("TABLE_NAME", "multi-hand-agent-data")

from common import config, db, schemas
import time


def main():
    if len(sys.argv) < 2:
        print("Usage: seed_admin.py <email>")
        sys.exit(1)
    email = sys.argv[1].strip().lower()
    print(f"Setting up admin profile for {email}")
    print(f"Note: add {email} to the ADMIN_EMAILS parameter of the stack.")
    # We can't know their sub until they sign in. The post-confirmation
    # Lambda already creates the profile. This script is a helper for
    # granting an existing user extra flags if you have their sub.
    print("To mark an existing user as admin, set the ADMIN_EMAILS stack parameter")
    print("and redeploy with:")
    print(f"  sam deploy --parameter-overrides AdminEmails=\"{email}\"")


if __name__ == "__main__":
    main()
