#!/usr/bin/env python3
"""Check this agent is ready to run: config parses and
keys are present. Never prints key values. Makes no network calls.

Usage:
  python3 check_setup.py            exit 0 if at least the minimum is ready
  python3 check_setup.py --dry-run  same checks, always exit 0 (for CI)
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_config  # noqa: E402

AGENT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# (env var, what it unlocks). At least MIN_ANY of ANY_OF must be set.
ANY_OF = []
MIN_ANY = 0
REQUIRED = []
OPTIONAL = [
    ("HEADCOUNT_GSC_ACCESS_TOKEN", "traffic at stake + URL Inspection; without it priorities assume zero traffic"),
    ("HEADCOUNT_GOOGLE_API_KEY", "CrUX field data and PageSpeed Insights lab data"),
]
# The crawler needs no key.


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    ok = True
    try:
        load_config()
        print("[ok] config.yaml parses")
    except SystemExit:
        ok = False
    for name, why in REQUIRED:
        has = bool(os.environ.get(name))
        ok = ok and has
        print("[%s] %s (%s)" % ("ok" if has else "missing", name, why))
    if ANY_OF:
        have = [n for n, _ in ANY_OF if os.environ.get(n)]
        for name, why in ANY_OF:
            print("[%s] %s (%s)" % ("ok" if name in have else "absent", name, why))
        if len(have) < MIN_ANY:
            ok = False
            print("[missing] need at least %d of the keys above" % MIN_ANY)
    for name, why in OPTIONAL:
        print("[%s] %s (optional: %s)" % ("ok" if os.environ.get(name) else "absent", name, why))
    print("READY" if ok else "NOT READY: see CONNECT.md")
    sys.exit(0 if (ok or a.dry_run) else 1)


if __name__ == "__main__":
    main()
