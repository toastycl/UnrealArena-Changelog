# Unreal Arena Changelog

Public, player-facing update history. No production server deployments are triggered by this repository.

- Manual entries: edit `data/manual.json` and commit to main.
- Automated entries: merged PRs with `changelog` and `deployed` labels, no `internal` label, and an explicitly approved public JSON note (see below).
- Dates reflect deployment when confirmed; historical backfills may use merge or record dates, as noted in descriptions. Internal entries are excluded.

## Setup

In Settings → Pages, choose GitHub Actions. For private source repositories, create a fine-grained token limited to approved repositories with Pull requests: Read and Metadata: Read; store it as `CHANGELOG_READ_TOKEN` in Actions secrets. Set Actions variable `CHANGELOG_REPOS` to a comma-separated list of approved owner/repository names. No token is exposed to the site.

## Public note format

Include this block in a PR body and apply labels only after production confirmation:

```changelog
{"date":"2026-12-06","area":"RankedBOT","type":"Improvement","title":"Example player-facing title","summary":"Example public description."}
```

Only the fields in this block are published. Never include internal hostnames, secrets, personal information or private links. Add `internal` to suppress a PR. The build scans approved repositories on pushes to main or manual runs. Entries with the same ID are deduplicated; a manual entry may override an automated entry by matching its generated ID (`owner/repo#number`).

Categories: RankedBOT, Game Server, Maps, Server Customizations, OmniView Caster Edition, PUGBOT, AimTrainer, Website, Infrastructure.
Types: New Feature, Improvement, Bug Fix, Balance, Infrastructure, Maintenance, Removed.
