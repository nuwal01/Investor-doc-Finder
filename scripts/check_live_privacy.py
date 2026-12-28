"""Run real RLS tests using the isolated browser-check accounts, never echoing credentials."""
import json
import os
from pathlib import Path

import pytest


def main():
    if os.getenv("IDF_RUN_LIVE_AUTH") != "1":
        raise SystemExit("Set IDF_RUN_LIVE_AUTH=1 to run real hosted account checks.")
    accounts = json.loads(Path(".local/live-accounts.json").read_text(encoding="utf-8"))
    for account in accounts:
        label = account["label"].upper()
        os.environ[f"IDF_TEST_USER_{label}_EMAIL"] = account["email"]
        os.environ[f"IDF_TEST_USER_{label}_PASSWORD"] = account["password"]
    return pytest.main(["tests/test_api.py", "-m", "live_auth", "-q", "--tb=short"])


if __name__ == "__main__":
    raise SystemExit(main())
