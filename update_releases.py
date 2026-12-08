import json
import os
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN")

HISTORY_FILE = "release-history.json"
LATEST_FILE = "releases.json"

# Load monitored repositories
with open("repositories.json", encoding="utf-8") as f:
    repositories = json.load(f)["repositories"]

# Load existing history
try:
    with open(HISTORY_FILE, encoding="utf-8") as f:
        history = json.load(f)
except FileNotFoundError:
    history = []

# Index existing releases to avoid duplicates
known = {
    (r["repository"], str(r["id"]))
    for r in history
}

latest_releases = []
new_releases = []

def fetch_releases(repository):
    """Retrieve all published releases, following pagination."""
    results = []
    url = f"{API}/repos/{repository}/releases?per_page=100"

    while url:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "GitHub-Release-Monitor"
        }

        if TOKEN:
            headers["Authorization"] = f"Bearer {TOKEN}"

        request = urllib.request.Request(url, headers=headers)

        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read())
            link_header = response.headers.get("Link", "")

        results.extend(data)

        # Find next page
        next_url = None

        for part in link_header.split(","):
            if 'rel="next"' in part:
                next_url = part.split(";")[0].strip().strip("<>")
                break

        url = next_url

    return results


for index, repository in enumerate(repositories, 1):

    print(f"[{index}/{len(repositories)}] Checking {repository}")

    try:
        upstream_releases = fetch_releases(repository)

    except urllib.error.HTTPError as error:
        if error.code == 404:
            upstream_releases = []
            print("  No releases found.")
        else:
            raise

    repository_releases = []

    for release in upstream_releases:

        # Ignore drafts
        if release.get("draft"):
            continue

        record = {
            "id": release["id"],
            "repository": repository,
            "tag_name": release.get("tag_name"),
            "name": release.get("name"),
            "published_at": release.get("published_at"),
            "html_url": release.get("html_url"),
            "prerelease": release.get("prerelease", False)
        }

        repository_releases.append(record)

        key = (repository, str(release["id"]))

        if key not in known:
            history.append(record)
            new_releases.append(record)
            known.add(key)

    # Select latest stable release
    stable = [
        r for r in repository_releases
        if not r["prerelease"] and r["published_at"]
    ]

    stable.sort(
        key=lambda r: r["published_at"],
        reverse=True
    )

    if stable:
        latest_releases.append(stable[0])
    else:
        latest_releases.append({
            "repository": repository,
            "tag_name": None,
            "name": None,
            "published_at": None,
            "html_url": None
        })

    time.sleep(0.1)


# Sort history newest first
history.sort(
    key=lambda r: r.get("published_at") or "",
    reverse=True
)

# Save latest release data
with open(LATEST_FILE, "w", encoding="utf-8") as f:
    json.dump(
        latest_releases,
        f,
        indent=2,
        ensure_ascii=False
    )

# Save complete historical data
with open(HISTORY_FILE, "w", encoding="utf-8") as f:
    json.dump(
        history,
        f,
        indent=2,
        ensure_ascii=False
    )

print("\n================================")
print("RELEASE MONITOR UPDATE COMPLETE")
print("================================")
print(f"Repositories checked: {len(repositories)}")
print(f"Latest releases found: {sum(1 for r in latest_releases if r['tag_name'])}")
print(f"Historical releases: {len(history)}")
print(f"New releases detected: {len(new_releases)}")
print("================================")
