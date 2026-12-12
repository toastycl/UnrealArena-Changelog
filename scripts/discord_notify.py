"""Publish only validated, deployed changelog entries. Never log webhook URLs."""
import os, json, base64, urllib.request, urllib.error, pathlib, sys

STATE_BRANCH = "discord-changelog-state"
STATE_PATH = "discord-state.json"
SITE = "https://toastycl.github.io/UnrealArena-Changelog/"
COLORS = {"New Feature": 0x3ba55c, "Improvement": 0x3498db, "Bug Fix": 0xe74c3c,
          "Balance": 0xf1c40f, "Infrastructure": 0x9b59b6, "Maintenance": 0x95a5a6,
          "Removed": 0x747f8d}

def github(path, method="GET", body=None):
    req = urllib.request.Request("https://api.github.com/repos/" + os.environ["GITHUB_REPOSITORY"] + path,
        data=None if body is None else json.dumps(body).encode(), method=method,
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json", "User-Agent": "UA-Changelog"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

def read_state():
    try:
        result = github("/contents/" + STATE_PATH + "?ref=" + STATE_BRANCH)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None, None
        raise
    state = json.loads(base64.b64decode(result["content"]))
    if not isinstance(state, dict) or any(v not in ("baseline", "pending", "sent") for v in state.values()):
        raise ValueError("Invalid Discord state")
    return state, result["sha"]

def save_state(state, sha):
    body = {"branch": STATE_BRANCH, "message": "Update Discord delivery ledger",
            "content": base64.b64encode(json.dumps(state, sort_keys=True, indent=2).encode()).decode()}
    if sha:
        body["sha"] = sha
    return github("/contents/" + STATE_PATH, "PUT", body)["content"]["sha"]

def payload(entry):
    return {"username": "Unreal Arena Changelog", "allowed_mentions": {"parse": []},
            "embeds": [{"author": {"name": "UNREAL ARENA — OFFICIAL CHANGELOG"},
                        "title": entry["title"], "description": entry["summary"],
                        "color": COLORS[entry["type"]], "url": SITE,
                        "fields": [{"name": "Category", "value": entry["area"], "inline": True},
                                   {"name": "Type", "value": entry["type"], "inline": True},
                                   {"name": "Date", "value": entry["date"], "inline": True},
                                   {"name": "Full changelog", "value": "[View all updates](" + SITE + ")"}],
                        "footer": {"text": "Unreal Arena • Official Updates"}}]}

def deliver(entry):
    url = os.environ.get("DISCORD_CHANGELOG_WEBHOOK", "")
    if not url.startswith("https://discord.com/api/webhooks/") or "?" in url or "#" in url:
        raise ValueError("Missing or invalid Discord webhook")
    request = urllib.request.Request(url + "?wait=true", data=json.dumps(payload(entry)).encode(),
                                     headers={"Content-Type": "application/json", "User-Agent": "UA-Changelog"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.load(response)
            if not result.get("id"):
                raise RuntimeError("No Discord message ID")
    except Exception:
        raise RuntimeError("Discord delivery not confirmed; pending ledger entry requires manual review") from None

def main():
    mode = os.environ.get("DISCORD_MODE", "preview")
    entries = json.loads(pathlib.Path("site/updates.json").read_text())
    state, sha = read_state()
    if mode == "baseline" or (mode == "bootstrap" and state is None):
        if state is not None:
            raise RuntimeError("Baseline already initialized; refusing reset")
        try:
            github("/git/refs", "POST", {"ref": "refs/heads/" + STATE_BRANCH, "sha": os.environ["GITHUB_SHA"]})
        except urllib.error.HTTPError as exc:
            if exc.code != 422:
                raise
            github("/git/ref/heads/" + STATE_BRANCH)
        historical = entries[1:] if mode == "bootstrap" else entries
        state = {e["id"]: "baseline" for e in historical}
        sha = save_state(state, None)
        print("Baseline initialized without sending historical messages.")
        if mode == "baseline":
            return
    if mode == "bootstrap":
        mode = "publish"
    if state is None:
        if mode == "preview":
            print("No baseline yet. Initialize before enabling delivery.")
            return
        raise RuntimeError("Baseline required before publishing")
    pending = [e for e in reversed(entries) if e["id"] not in state]
    unresolved = [k for k,v in state.items() if v == "pending"]
    print(f"New entries: {len(pending)}; unresolved deliveries: {len(unresolved)}")
    if mode == "preview":
        for e in pending:
            print(json.dumps(payload(e), ensure_ascii=False))
        return
    if mode != "publish":
        raise ValueError("Invalid mode")
    if unresolved:
        raise RuntimeError("Resolve pending delivery before sending additional messages")
    if not os.environ.get("DISCORD_CHANGELOG_WEBHOOK"):
        raise RuntimeError("Discord webhook secret missing")
    for e in pending:
        state[e["id"]] = "pending"
        sha = save_state(state, sha)
        deliver(e)
        state[e["id"]] = "sent"
        sha = save_state(state, sha)
        print("Delivered one new changelog entry.")

if __name__ == "__main__":
    main()
