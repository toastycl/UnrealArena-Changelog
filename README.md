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

## Discord delivery

Discord uses only the generated public feed after successful Pages deployment. The webhook URL is stored in the repository Actions secret `DISCORD_CHANGELOG_WEBHOOK`; do not put it in code or logs.

Activation:
1. Merge the integration PR. Normal pushes initially run in preview mode (no messages).
2. In Actions → Publish changelog → Run workflow, select main and `baseline`. This records all currently published IDs without sending them.
3. Run `preview` to inspect new candidate messages without sending.
4. Set the Actions repository variable `DISCORD_CHANGELOG_ENABLED` to `true` to enable future pushes. Manual runs default to preview; choose `publish` explicitly to deliver new entries on demand.

The `discord-changelog-state` branch stores delivery statuses by stable ID, not webhook credentials or message bodies. Do not delete or reset it. Editing a previously seen entry does not repost it. No schedule is added. The existing Pages concurrency group serializes delivery.

If an entry remains pending (for example, after a network failure or interrupted run), inspect the Discord channel before changing its ledger status. If the message exists, mark its ID sent; if definitely absent, remove only that pending ID and run publish again. Never reset the entire ledger. A failure stops further delivery rather than risking duplicate messages. Disabling the variable stops automatic sends but preserves history.
