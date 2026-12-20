import json, os, re, pathlib, urllib.request, datetime, hashlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
AREAS = {"RankedBOT","Game Server","Maps","Server Customizations","OmniView Caster Edition","PUGBOT","Website","Infrastructure"}
TYPES = {"New Feature","Improvement","Bug Fix","Balance","Infrastructure","Maintenance","Removed"}
EXCLUDED_REPO = "toastycl/aimtrainer-ut99"

def excluded(note, ident):
    if not isinstance(note, dict):
        raise ValueError("Invalid public note")
    if ident.lower().split("#", 1)[0] == EXCLUDED_REPO:
        return True
    return any("aimtrainer" in str(note.get(field, "")).lower()
               for field in ("area", "title", "summary", "download"))

def validate(note, ident):
    fields = ("date","area","type","title","summary")
    if not isinstance(note, dict) or not all(isinstance(note.get(k), str) and note[k].strip() for k in fields):
        raise ValueError("Invalid public note")
    date = datetime.date.fromisoformat(note["date"])
    if date > datetime.datetime.now(datetime.timezone.utc).date() or note["area"] not in AREAS or note["type"] not in TYPES or len(note["title"]) > 140 or len(note["summary"]) > 1500:
        raise ValueError("Invalid public note fields")
    return {"id":ident, **{k:note[k] for k in fields}}
def api(path):
    token = os.environ.get("CHANGELOG_READ_TOKEN")
    headers = {"Accept":"application/vnd.github+json","User-Agent":"UA-Changelog","X-GitHub-Api-Version":"2022-11-28"}
    if token: headers["Authorization"] = "Bearer " + token
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com"+path, headers=headers), timeout=30) as response:
        return json.load(response)
def main():
    merged = {}
    for repo in filter(None, (r.strip() for r in os.environ.get("CHANGELOG_REPOS","").split(","))):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repo): raise ValueError("Invalid repository")
        if repo.lower() == EXCLUDED_REPO:
            continue
        page=1
        while True:
            prs=api(f"/repos/{repo}/pulls?state=closed&per_page=100&page={page}")
            for pr in prs:
                labels={l["name"].lower() for l in pr["labels"]}
                if not pr.get("merged_at") or not {"changelog","deployed"} <= labels or "internal" in labels: continue
                blocks=re.findall(r"^\x60\x60\x60changelog\s*\n(.*?)\n\x60\x60\x60\s*$",pr.get("body") or "",re.M|re.S)
                if len(blocks)!=1: continue
                ident=f"{repo.lower()}#{pr['number']}"
                note = json.loads(blocks[0])
                if not excluded(note, ident):
                    merged[ident]=validate(note,ident)
            if len(prs)<100: break
            page+=1
    for note in json.loads((ROOT/"data/manual.json").read_text()):
        ident=note["id"]
        if not isinstance(ident,str) or not ident: raise ValueError("Missing ID")
        if excluded(note, ident):
            continue
        merged[ident]=validate(note,ident)
        if "release_notes" in note:
            notes=note["release_notes"]
            if not isinstance(notes,list) or not 1 <= len(notes) <= 100 or not all(isinstance(item,str) and item.strip() and len(item) <= 1000 for item in notes):
                raise ValueError("Invalid public release notes")
            merged[ident]["release_notes"]=notes
        if "download" in note:
            url=note["download"]
            if not isinstance(url,str) or not (re.fullmatch(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/releases/(?:tag/[A-Za-z0-9_.-]+|download/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)",url) or re.fullmatch(r"downloads/[A-Za-z0-9_.-]+\.zip",url)):
                raise ValueError("Invalid public download link")
            merged[ident]["download"]=url
    target=ROOT/"site/downloads/CTF-MangoLokoo-UA_v4Viales.zip"
    target.parent.mkdir(parents=True,exist_ok=True)
    archive=b"".join((ROOT/f"data/downloads/mangolokoo.part{i}").read_bytes() for i in range(3))
    if hashlib.sha256(archive).hexdigest()!="7689e4a38d801a6c9d27cbe8f2e68f989c47ea0e262ba3c6fbee621834668471":
        raise ValueError("Map archive checksum mismatch")
    target.write_bytes(archive)
    # Exclude entries not intended for the public feed.
    for ident in ("toastycl/rankedbot-unrealarena#10", "toastycl/rankedbot-unrealarena#14"):
        merged.pop(ident, None)
    entries=sorted(merged.values(),key=lambda e:(e["date"],e["id"]),reverse=True)
    (ROOT/"site/updates.json").write_text(json.dumps(entries,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__": main()
