"""Refresh the "Recently Active" block in README.md with the owner's latest public repos.

Replaces everything between the <!-- recent_repos starts --> and
<!-- recent_repos ends --> markers. Uses only the standard library.
"""

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "Ricobyter")
README = Path(__file__).resolve().parents[2] / "README.md"
LIMIT = 6
START, END = "<!-- recent_repos starts -->", "<!-- recent_repos ends -->"


def fetch_repos():
    url = f"https://api.github.com/users/{OWNER}/repos?per_page=100&sort=pushed"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "readme-updater"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as resp:
        return json.load(resp)


def render(repos):
    picked = [
        r for r in repos
        if not r["fork"] and not r["archived"] and r["name"].lower() != OWNER.lower()
    ]
    picked.sort(key=lambda r: r["pushed_at"], reverse=True)

    lines = []
    for r in picked[:LIMIT]:
        parts = [f"[**{r['name']}**]({r['html_url']})"]
        if r.get("description"):
            desc = r["description"].strip()
            parts.append(desc if len(desc) <= 80 else desc[:77].rstrip() + "…")
        if r.get("language"):
            parts.append(f"`{r['language']}`")
        parts.append(f"updated {r['pushed_at'][:10]}")
        lines.append("- " + " · ".join(parts))
    return "\n".join(lines)


def main():
    text = README.read_text(encoding="utf-8")
    block = render(fetch_repos())
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
    if not pattern.search(text):
        sys.exit("Markers not found in README.md")
    new_text = pattern.sub(lambda _: f"{START}\n{block}\n{END}", text)
    if new_text != text:
        README.write_text(new_text, encoding="utf-8", newline="\n")
        print("README updated")
    else:
        print("README already up to date")


if __name__ == "__main__":
    main()
