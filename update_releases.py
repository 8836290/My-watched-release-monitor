import json
import os
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN")

with open("repositories.json", encoding="utf-8") as f:
    repositories = json.load(f)["repositories"]

results = []

for index, repository in enumerate(repositories, 1):
    print(f"[{index}/{len(repositories)}] Checking {repository}")

    url = f"{API}/repos/{repository}/releases/latest"

    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "GitHub-Release-Monitor",
            **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {})
        }
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            release = json.loads(response.read())

        results.append({
            "repository": repository,
            "tag_name": release.get("tag_name"),
            "name": release.get("name"),
            "published_at": release.get("published_at"),
            "html_url": release.get("html_url")
        })

    except urllib.error.HTTPError as error:
        if error.code == 404:
            results.append({
                "repository": repository,
                "tag_name": None,
                "name": None,
                "published_at": None,
                "html_url": None
            })
        else:
            raise

    time.sleep(0.1)

with open("releases.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

print(f"\nFinished! Checked {len(results)} repositories.")

print(
    "Repositories with releases:",
    sum(1 for r in results if r["tag_name"])
)

print("Updated:", datetime.now(timezone.utc).isoformat())
