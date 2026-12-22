# Run learn-from-pr after every merge

A hook in [`.claude/settings.json`](../../settings.json) runs [`hook.sh`](hook.sh) each time Claude
Code runs `gh pr merge`. `LEARN_FROM_PR` decides what happens then:

| Mode | What it does | Sure to run? | Permissions |
| --- | --- | --- | --- |
| `ask` (default) | Tells Claude to run the skill, which works in a background sub-agent of your session | Nearly always: Claude still decides | Those of your session |
| `force` | Starts [`worker.sh`](worker.sh), a separate `claude -p` in the background | Yes, Claude has no say | A short fixed list |
| `off` | Nothing | - | - |

## Turn on force mode

For you only, in `.claude/settings.local.json` (keep that file out of git), then start a new session:

```json
{
  "env": { "LEARN_FROM_PR": "force" }
}
```

It needs `gh` (signed in), `jq` and `claude` on your `PATH`, and the skill on the branch you merge
into. The worker makes a worktree of its own in a temporary folder and removes it afterwards, so your
checkout is not touched. It can push only `learn/pr-<n>`, open a PR from it, and comment on the merged
PR. It cannot merge. Each run is a session of its own that you pay for, stopped at 3 dollars;
`LEARN_FROM_PR_BUDGET` changes that.

The log is `learn-from-pr-<n>.log` in your temporary folder (`$TMPDIR`, or `/tmp`).

## What the hook does not see

- **A merge with the button on GitHub, or in your own terminal.** The hook sees only what Claude Code
  runs. Run `/learn-from-pr <n>` for those.
- **`gh pr merge --auto`.** Nothing is merged yet when the command ends. Run the skill later.

To catch every merge, whoever makes it, start the skill from a GitHub Action on `pull_request`,
type `closed`, when `github.event.pull_request.merged` is true.

## Try it without posting anything

- In a session: `/learn-from-pr <n> --dry-run`
- The forced worker: `bash .claude/skills/learn-from-pr/worker.sh <n> --dry-run`

## Use it in another repository

Copy this folder to `.claude/skills/`, and the `hooks` part of `.claude/settings.json`. At the
top of `worker.sh`, set `check` to the command that runs that repository's checks.
