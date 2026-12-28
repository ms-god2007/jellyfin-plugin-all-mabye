#!/usr/bin/env python3
"""Find Jellyfin plugins on GitHub and in plugin repositories, write PLUGINS.md."""
import json, os, re, time, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta

TOKEN = os.getenv("GITHUB_TOKEN")
QUERIES = ["topic:jellyfin-plugin", "topic:jellyfin-plugins",
           "jellyfin-plugin in:name", "jellyfin plugin in:name,description"]

def get_json(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": "jellyfin-plugin-list", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8-sig"))

def github_search(query):
    headers = {"Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    for page in range(1, 11):  # GitHub returns at most 1000 results per query
        url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(
            {"q": query + " fork:false", "per_page": 100, "page": page})
        for attempt in range(3):
            try:
                items = get_json(url, headers)["items"]
                break
            except urllib.error.HTTPError as e:
                if e.code not in (403, 429) or attempt == 2:
                    raise
                time.sleep(65)
        yield from items
        if len(items) < 100:
            return
        time.sleep(2 if TOKEN else 7)

def cell(text, limit=140):
    text = re.sub(r"[\r\n|<>\[\]]+", " ", text or "").strip()
    return text if len(text) <= limit else text[:limit - 1] + "…"

def main():
    repos = {}
    for q in QUERIES:
        for r in github_search(q):
            repos[r["full_name"]] = r
        print(f"{q}: {len(repos)} total")

    catalog, failed = {}, []
    with open("sources.txt") as f:
        sources = [l.strip() for l in f if l.strip() and not l.startswith("#")]
    for url in sources:
        try:
            for p in get_json(url):
                key = (p.get("guid") or p["name"]).lower()
                catalog.setdefault(key, (p, url))
        except Exception as e:
            failed.append(url)
            print(f"skipped {url}: {e}")

    out = ["# Jellyfin plugins", "",
           f"Updated {date.today()}. Third-party plugins are not vetted, so check them before installing.", "",
           f"## In plugin repositories ({len(catalog)})", "",
           "| Plugin | Description | Repository URL |", "|---|---|---|"]
    for p, url in sorted(catalog.values(), key=lambda x: x[0]["name"].lower()):
        out.append(f"| {cell(p['name'])} | {cell(p.get('overview') or p.get('description'))} | {url} |")

    cutoff = str(date.today() - timedelta(days=365))
    found = sorted(repos.values(), key=lambda r: -r["stargazers_count"])
    out += ["", f"## Found on GitHub ({len(found)})", "",
            "Search results, so some may not be actual plugins.", "",
            "| Project | Stars | Last push | Description |", "|---|---|---|---|"]
    for r in found:
        pushed = (r["pushed_at"] or "")[:10]
        note = " (archived)" if r["archived"] else " (stale)" if pushed < cutoff else ""
        out.append(f"| [{r['full_name']}]({r['html_url']}) | {r['stargazers_count']} | {pushed}{note} | {cell(r['description'])} |")
    if failed:
        out += ["", "## Sources that could not be read", ""] + [f"- {u}" for u in failed]
    with open("PLUGINS.md", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

if __name__ == "__main__":
    main()
