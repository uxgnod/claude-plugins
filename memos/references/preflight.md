# Preflight handbook — handling env.status

Every `memosctl` subcommand runs an environment self-check and returns an `env`
block. It auto-fixes the safe things silently; only the statuses below need you
(the agent) to act.

```json
"env": {
  "status": "READY | NEEDS_INIT | NEEDS_RESTORE | CONFLICT | OFFLINE",
  "memos_home": "/Users/x/.memos",
  "git": {"repo": true, "remote": "git@…", "behind": 0, "last_pull": "…", "push_queued": false},
  "db":  {"present": true, "fresh": true, "count": 1234}
}
```

## Auto-fixed (no action needed)

- **db missing / stale / corrupt** → rebuilt from markdown automatically.
- **behind remote** (read commands, throttled) → best-effort `git pull` then rebuild.
  Offline just degrades; it does not fail.

## Needs your decision

### NEEDS_INIT — `$MEMOS_HOME` not set up
Run the init wizard. Ask: **restore from an existing remote, or start fresh?**
- Fresh: `memosctl init [--remote <url>]` — creates the dir tree, `git init`, optional
  remote, writes config, builds an empty db, first commit. If they have no remote yet,
  help them create one (e.g. `gh repo create <name> --private`) — recommend **private**.
- Restore: see below.

### NEEDS_RESTORE — config has a remote but local memos are empty
Typical on a new machine right after installing the plugin.
Run: `memosctl init --restore --remote <url>` → clones the remote into `$MEMOS_HOME`,
builds the db, done.

### CONFLICT — git merge conflict
Rare (one file per memo, unique ids). The conflicting files are in
`env.git.conflicts`. Open them, help the user keep both memos (they are independent
notes), then stage and commit. Re-run `/memos:sync`.

### OFFLINE — no network
Local work continues normally; writes are committed locally and `push_queued` is set.
Tell the user it will sync next time. Never block a capture on the network.

## Writes always succeed locally first
`/memos:add` writes the md, commits, and pushes best-effort. If push fails it is
queued — a memo is never lost because the network is down.
