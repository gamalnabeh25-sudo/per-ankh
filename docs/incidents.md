# Incidents

What went wrong, how it surfaced, what fixed it, and the rule it left behind. Each
entry is written for whoever runs the next window.

## 2026-12-15: the disk cleanup deleted the repository

**What happened.** The workspace disk reached 94% of its cap, so the build agent
deleted a set of stale directories under `/tmp`, including `/tmp/freshclone`. That
directory was not a spare copy. It was the git repository behind every worktree in
`/tmp`: the worktrees carried only a `gitdir:` pointer into it. Deleting it removed
the object database, and with it every commit that existed only on that machine:

- the candidate commit prepared for the midnight window,
- the branch that re-cut the atlas,
- the branch that gave every baseline line an owner and a date.

Pushed history was unaffected: `origin/main` was on the remote, and the 78 remote
branches were intact.

**How it surfaced.** The next `git` command in a worktree failed with
`fatal: not a git repository: /tmp/freshclone/.git/worktrees/...`. Until that
command ran, the tree looked healthy: files present, gates passing, nothing to
suggest the history underneath was gone.

**What fixed it.** The working trees had survived, so the content had survived. The
repository was cloned again from the remote, and the candidate tree was rebuilt from
the surviving worktree. The rebuild was proved, not assumed:

- `git diff --stat` against `origin/main`: 23 files, +275/-132, the same numbers the
  lost commit had.
- `build/publish.sh`: exit 0, `GATES PASS`.
- the atlas patch applied to the rebuilt tree failed at `index.html:1480` and nowhere
  else, exactly as it had on the lost commit, and applied cleanly on `origin/main`.

The rebuilt commit has a different hash from the lost one. The content is identical;
the hash cannot be, because a commit is its parents and its time as well as its tree.

**Rules.**

1. Before any `rm -rf` under `/tmp`, run `git worktree list --porcelain`. A path that
   appears there, and the repository its worktrees point into, are not deletable.
2. The working clone lives outside `/tmp`, where nothing cleans it automatically.
3. A commit that exists only on one machine is one `rm` away from not existing. Push
   it, or export it, before it matters.
4. When a tree has to be rebuilt, prove it with numbers against the remote, not with
   a memory of what it contained.
