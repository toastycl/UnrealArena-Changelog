import json, os, re, pathlib, urllib.request, datetime
ROOT = pathlib.Path(__file__).resolve().parents[1]
AREAS = {"RankedBOT","Game Server","Maps","Server Customizations","OmniView Caster Edition","PUGBOT","AimTrainer","Website","Infrastructure"}
TYPES = {"New Feature","Improvement","Bug Fix","Balance","Infrastructure","Maintenance","Removed"}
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
        page=1
        while True:
            prs=api(f"/repos/{repo}/pulls?state=closed&per_page=100&page={page}")
            for pr in prs:
                labels={l["name"].lower() for l in pr["labels"]}
                if not pr.get("merged_at") or not {"changelog","deployed"} <= labels or "internal" in labels: continue
                blocks=re.findall(r"^\x60\x60\x60changelog\s*\n(.*?)\n\x60\x60\x60\s*$",pr.get("body") or "",re.M|re.S)
                if len(blocks)!=1: continue
                ident=f"{repo.lower()}#{pr['number']}"
                merged[ident]=validate(json.loads(blocks[0]),ident)
            if len(prs)<100: break
            page+=1
    for note in json.loads((ROOT/"data/manual.json").read_text()):
        ident=note["id"]
        if not isinstance(ident,str) or not ident: raise ValueError("Missing ID")
        merged[ident]=validate(note,ident)
    # Exclude entries not intended for the public feed.
    for ident in ("toastycl/rankedbot-unrealarena#10", "toastycl/rankedbot-unrealarena#14"):
        merged.pop(ident, None)
    entries=sorted(merged.values(),key=lambda e:(e["date"],e["id"]),reverse=True)
    (ROOT/"site/updates.json").write_text(json.dumps(entries,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__": main()
