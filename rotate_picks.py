#!/usr/bin/env python3
"""rotate_picks.py - sets this month's Editor's picks from the shortlist in data/highlights.json.

    python rotate_picks.py            picks for the current month (UTC)
    python rotate_picks.py 2027-03    picks for another month (to preview)

Only tools that are listed (verified), have a checked country source and are not Featured can be picked.
The same month always gives the same picks, so running it twice changes nothing.
"""
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
HL = os.path.join(ROOT, "data", "highlights.json")
TOOLS = os.path.join(ROOT, "data", "tools.json")
NOT_A_COUNTRY = {"", "eu-friendly", "eu", "europe", "unknown"}


def main():
    month = sys.argv[1] if len(sys.argv) > 1 else datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m")
    year, mon = (int(x) for x in month.split("-"))
    hl = json.load(open(HL, encoding="utf-8"))
    tools = {(t.get("name") or "").strip().lower(): t for t in json.load(open(TOOLS, encoding="utf-8"))["tools"]}
    featured = {n.lower() for n in hl.get("featured", [])}
    per_month = int(hl.get("picks_per_month", 2))

    pool, skipped = [], []
    for name in hl.get("pick_pool", []):
        t = tools.get(name.strip().lower())
        ok = (t is not None and t.get("verified") and t.get("country_source")
              and (t.get("country") or "").strip().lower() not in NOT_A_COUNTRY
              and name.lower() not in featured)
        (pool if ok else skipped).append(t["name"] if ok else name)
    for s in skipped:
        print("  skipped (not listed, or no checked country):", s)
    if len(pool) < per_month:
        print(f"Only {len(pool)} usable tools in pick_pool; picks left unchanged. Add more names to pick_pool.")
        return

    start = ((year * 12 + mon - 1) * per_month) % len(pool)
    picks = [pool[(start + i) % len(pool)] for i in range(per_month)]
    if picks == hl.get("picks") and hl.get("rotated") == month:
        print(f"{month}: picks already set: {', '.join(picks)}")
        return
    hl["picks"], hl["rotated"] = picks, month
    with open(HL, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(hl, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(f"{month}: Editor's picks are now {', '.join(picks)} ({len(pool)} tools in the shortlist).")


if __name__ == "__main__":
    main()
