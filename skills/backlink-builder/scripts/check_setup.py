#!/usr/bin/env python3
"""Check that the keys and files this agent needs are present. Never prints key values.

Each group passes if ANY one of its env vars is set (alternatives), unless marked required_all.
Usage: python3 check_setup.py [--dry-run]
"""
import argparse
import os
import sys

GROUPS = [
    {"name": "backlink data (one of)", "vars": ["DATAFORSEO_LOGIN", "AHREFS_API_KEY"], "needed": False},
    {"name": "traffic estimates", "vars": ["DATAFORSEO_LOGIN", "AHREFS_API_KEY"], "needed": False},
    {"name": "Search Console", "vars": ["GSC_SITE_URL"], "needed": False},
    {"name": "email drafts (Gmail MCP)", "vars": ["GMAIL_MCP_ENABLED"], "needed": False},
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="show what would be checked, check nothing")
    args = ap.parse_args(argv)
    if args.dry_run:
        for g in GROUPS:
            print("would check %-28s any of %s%s" % (g["name"], ", ".join(g["vars"]), "" if g["needed"] else " (optional)"))
        return 0
    missing = 0
    for g in GROUPS:
        present = [v for v in g["vars"] if os.environ.get(v)]
        if g.get("all"):
            ok = len(present) == len(g["vars"])
        else:
            ok = bool(present)
        state = "ok" if ok else ("MISSING" if g["needed"] else "not set (optional)")
        print("%-28s %s" % (g["name"], state))
        if not ok and g["needed"]:
            missing += 1
    print("See CONNECT.md for where to get each key.")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
