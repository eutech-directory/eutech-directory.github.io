"""
agent_files.py - builds the files AI assistants and agents read, from data/tools.json:

  llms.txt          a short, honest map of the site for AI assistants (numbers come from the data)
  api/tools.json    every listed tool as JSON (hidden tools are never included)

Called by build_pages.py, so GitHub rebuilds these automatically when data/ changes.

    python agent_files.py
"""
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = "https://eutech.directory"
MCP_CAT = "MCP Servers"
ALWAYS_HOME = {"Legis-Link MCP"}
OPEN_LABEL = "Open source (self-hosted)"
CAT_ORDER = ["Project Management", "Developer Tools", "Email & Communication", "Security & Privacy",
             "Analytics & Data", "Storage & Backup", "AI & Automation", "Cloud & Hosting",
             "Finance & Payments", "HR & Team", "Marketing & SEO", "Other"]


def slug(s):
    return re.sub(r"[^a-z0-9]", "-", (s or "").lower()).strip("-")


def fix_text(s):
    s = s or ""
    if "Ã" in s or "Â" in s:
        try:
            s = s.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return " ".join(s.split())


def listed_tools(data):
    out, seen = [], set()
    for t in data["tools"]:
        if not t.get("verified"):
            continue
        if t.get("category") == MCP_CAT and t.get("name") not in ALWAYS_HOME:
            continue
        s = slug(t.get("name"))
        if not s or s in seen:
            continue
        seen.add(s)
        out.append(t)
    out.sort(key=lambda t: (t.get("category") or "Other", (t.get("name") or "").lower()))
    return out


def alternative_pages():
    pages = []
    alt = ROOT / "alternatives"
    if alt.is_dir():
        for d in sorted(alt.iterdir()):
            f = d / "index.html"
            if d.is_dir() and f.exists():
                m = re.search(r"<title>(.*?)</title>", f.read_text(encoding="utf-8", errors="ignore"), re.S)
                title = (m.group(1) if m else d.name.replace("-", " ")).split(" — ")[0].split(" - eutech")[0].strip()
                pages.append((title, f"{BASE}/alternatives/{d.name}/"))
    return pages


def main():
    data = json.loads((ROOT / "data" / "tools.json").read_text(encoding="utf-8"))
    tools = listed_tools(data)
    business = [t for t in tools if t.get("category") != MCP_CAT]
    mcp_count = sum(1 for t in data["tools"] if t.get("verified") and t.get("category") == MCP_CAT
                    and t.get("name") not in ALWAYS_HOME)
    confirmed = sum(1 for t in business if t.get("country_source"))
    open_src = sum(1 for t in business if t.get("country") == OPEN_LABEL)
    counts = Counter(t.get("category") or "Other" for t in business)
    cats = [c for c in CAT_ORDER if counts.get(c)] + sorted(c for c in counts if c not in CAT_ORDER)
    today = date.today().isoformat()

    # ---- api/tools.json ----
    rows = []
    for t in tools:
        name = t.get("name") or ""
        row = {"name": name, "category": t.get("category") or "Other",
               "description": fix_text(t.get("description"))[:300],
               "website": t.get("website") or "",
               "page": f"{BASE}/tools/{slug(name)}/",
               "replaces": t.get("replaces") or ""}
        c = t.get("country") or ""
        if name in ALWAYS_HOME:
            row["regions_covered"] = c
        elif c == OPEN_LABEL:
            row["type"] = "open-source project, self-hosted"
        else:
            row["country"] = c
            if t.get("country_source"):
                row["country_source"] = t["country_source"]
        rows.append(row)
    feed = {
        "name": "eutech.directory - listed tools",
        "description": "Software from European companies and open-source self-hosted projects, listed as alternatives "
                       "to US software. Only listed tools are included; tools whose home country could not be "
                       "confirmed are hidden until checked.",
        "url": f"{BASE}/api/tools.json",
        "updated": today,
        "count": len(rows),
        "fields": {"country": "company home country", "country_source": "page where the country was checked",
                   "type": "set for open-source projects with no company behind them",
                   "regions_covered": "jurisdictions a compliance tool covers (not where the company is based)"},
        "tools": rows,
    }
    (ROOT / "api").mkdir(exist_ok=True)
    (ROOT / "api" / "tools.json").write_text(json.dumps(feed, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # ---- llms.txt ----
    lines = [
        "# eutech.directory",
        "",
        f"> A directory of software from European companies (EU, EEA, UK and Switzerland) and open-source "
        f"self-hosted projects, listed as alternatives to US software. {len(tools):,} tools across "
        f"{len(cats)} categories, plus a separate directory of {mcp_count:,} MCP servers. Updated {today}.",
        "",
        "## How listings are checked",
        "",
        f"- {confirmed:,} listings have their company's home country confirmed on the company's own website "
        "(legal notice, imprint, terms or company register). The page checked is kept with each listing.",
        f"- {open_src:,} listings are open-source projects you host yourself; there is no company behind them to check.",
        "- Tools whose country could not be confirmed are hidden until they are checked.",
        "- A European company does not automatically mean your data stays in Europe. Check where each provider "
        "stores data before you switch.",
        "- Featured tools and Editor's picks are chosen by the editors. No listing pays for placement.",
        "",
        "## Data for AI agents",
        "",
        f"- [All listed tools as JSON]({BASE}/api/tools.json): name, category, country, source checked, website, page",
        f"- [Sitemap]({BASE}/sitemap.xml)",
        "",
        "## Categories",
        "",
    ]
    lines += [f"- [{c}]({BASE}/category/{slug(c)}/): {counts[c]:,} tools" for c in cats]
    alts = alternative_pages()
    if alts:
        lines += ["", "## European alternatives to popular US tools", ""]
        lines += [f"- [{title}]({url})" for title, url in alts]
    lines += [
        "",
        "## MCP servers",
        "",
        f"- [Directory of {mcp_count:,} MCP servers]({BASE}/mcp-servers/), kept separate from the software directory",
        "",
        "## Contact",
        "",
        "- hello@eutech.directory",
        "- [Submit a tool](" + BASE + "/#submit)",
        "",
    ]
    (ROOT / "llms.txt").write_text("\n".join(lines), encoding="utf-8")
    print(f"Built llms.txt and api/tools.json ({len(rows):,} listed tools, {confirmed:,} with a checked country, "
          f"{open_src:,} open source)")


if __name__ == "__main__":
    main()
