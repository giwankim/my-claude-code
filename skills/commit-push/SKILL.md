---
name: commit-push
model: sonnet
description: Commit working-tree changes and push to origin with Angular-style messages. Splits changes that span several scopes into separate commits after showing a proposal; `--single`/`-1` or phrases like "as one commit" override that. Can be limited to explicit `@file` args or an interactive `--select`/`-i` picker, and always holds back likely secrets. Use whenever the user asks to commit, check in, save, land, or push work, in any wording - "commit this", "commit and push", "push my changes", "check in these changes", "save my work", "wrap this up", "/commit-push" - or wants to choose which changed files go into a commit, or to split a commit by scope. Also use to push commits that already exist locally. Finishing a coding task is not by itself a request to commit.
---

# Commit and Push

Turn the working tree into one or more cohesive commits, then push once.

## Ground rules

- **No `Co-authored-by:` lines** in any commit message, whatever recent commits,
  templates, or tool defaults do. The user does not want them.
- **Commit only what the user opted in to.** Stage files by explicit path, never
  with `git add -A`, `git add .`, or a directory path.
- **New commits only.** Never `--amend`, never force-push. Don't pull or rebase
  for the user either; report that it is needed.
- **The request already covers the push.** Don't ask for confirmation first: a
  chat answer can't grant shell permission, so it only adds a prompt.

## 1. Look at the state

Run in parallel: `git status`, `git diff HEAD`, `git log --oneline -5`, and
`git ls-files --others --exclude-standard`. The last one matters because
`git status` shows a new directory as one `dir/` line, hiding the files inside
from grouping and from the secret check.

If a merge, rebase, or cherry-pick is in progress, stop and say so. Regrouping
files would break it.

**Clean tree:** there may still be commits to push, for example when an earlier
run's push was denied.

| Branch | Do |
|--------|----|
| Ahead of upstream | Go to step 6 |
| No upstream, `git rev-list --count HEAD --not --remotes=origin` > 0 | Go to step 6 |
| No upstream, count is 0 | Stop: pushing would only create an empty remote branch |
| Up to date, behind, or diverged | Stop and report which one it is |

## 2. Choose the files

**Candidates**, first match wins:

1. Explicit `@file` arguments. If `--select` was passed as well, say that the
   explicit files win.
2. `--select` / `-i`: show a numbered list of changed files with their M/A/D/??
   status and accept numbers and ranges (`1,3-5`). Ignore out-of-range numbers
   with a warning. If nothing valid was chosen, stop.
3. Every modified, staged, deleted, and untracked file.

**Hold back likely secrets**, on every path. No flag or explicit file argument
overrides this, because a pushed secret has to be treated as leaked.

- `.env` and `.env.*`, except templates such as `.env.example` that hold only
  placeholders
- Private keys: `*.pem`, `*.key`, `*.p12`, `id_rsa*`, `id_ed25519*` and similar
  (`.pub` files are fine)
- `credentials*`, `*credentials.json`, and files whose name contains `secret` or
  `token`, unless the content is plainly harmless (`tokenizer.py`)
- Any file where the diff shows a real-looking credential, whatever its name

When unsure, hold it back. Name every held-back file in your reply. For a false
positive, the user can rename the file or commit it outside this skill.

## 3. Decide how many commits

**One commit** if the user passed `--single` or `-1`, clearly asked for it ("as one
commit", "single commit", "all together"), or picked files with `@file` or
`--select`. Mention an override in your reply. Read for intent: "commit this as
one last sanity check" is not an override.

**Otherwise group by scope:**

| Path | Scope |
|------|-------|
| `skills/<name>/...` | `<name>` |
| `.github/...` | `ci` |
| any other `<dir>/...` | `<dir>` |
| root build files (`Makefile`, `Dockerfile`, `package.json`, `pyproject.toml`, ...) | `build` |
| root `*.md` | `docs` |
| other root files | `chore` |

Files with the same scope form one group, even through different rows: root
`README.md` and `docs/guide.md` are both `docs`.

Tests belong with the code they test. Move a test file into the scope its path or
name points to (`tests/test_hooks.sh` goes with `hooks`), or into the only
non-test scope if there is just one. Otherwise tests form their own `tests` group.

One group: go straight to step 4. Two or more: propose the split. Show each
commit's subject line and its files with their status, and ask with exactly these
options:

1. `Yes — create N commits as proposed`
2. `Combine into a single commit`
3. `Adjust groupings (custom)`: show the unassigned files as a numbered list and
   let the user pick the next group, repeating until every file is assigned. Also
   offer "all remaining files in one final commit" and "cancel", which discards
   the custom groups and returns to this proposal.

With more than 5 groups, say that the change is unusually scattered and point to
options 2 and 3.

### Asking questions (Claude Code and Codex)

Use the host's question tool: `AskUserQuestion` in Claude Code; in Codex,
`request_user_input_async`, or `request_user_input` where the current mode allows
it. Without one, ask in chat and end the turn. Keep the file list or preview in
the question text and accept free text for numbers. Only a real answer counts: a
tool that returns early or a preselected option is not a decision, so don't touch
the index until the user has answered.

## 4. Commit each group

Before the first commit:

1. If files are already staged, warn that the skill restages whole files, so a
   partial `git add -p` selection will be lost. Print `git write-tree` with the
   warning; the staged version stays recoverable from that tree.
2. Clear the index with `git restore --staged :/` (`git reset` if the repository
   has no commits yet).
3. Save `git status --porcelain` as the baseline for step 5. Taking it after the
   index is cleared is what makes it comparable later.

Then, for each group in order:

1. `git add` that group's files by path.
2. Commit, passing the message through a HEREDOC:

   ```text
   type(scope): lowercase imperative subject, no trailing period

   - one concrete change per bullet
   ```

   Types: `feat`, `fix`, `docs`, `refactor`, `perf`, `test`, `style`, `build`,
   `ci`, `chore`. Use the dominant one if the group is mixed. Follow recent
   commits for tone.

**If a pre-commit hook fails:** when a formatter or linter can fix it, run the
fixer, restage only this group's files, and commit again, at most twice. When it
is a check with nothing to auto-fix (tests, schema, integrity), don't retry.

If the group still can't be committed, stop there: no further groups, no step 5,
no push. A partial push would publish half of a change set. Earlier commits stay
local. Report as described in step 7.

## 5. Pick up what hooks changed

Repo-wide hooks can modify files outside the group being committed. Compare
`git status --porcelain` with the baseline:

- **A candidate file is dirty again:** a hook did it, since every candidate was
  just committed. Commit these files as `style: ...` or
  `chore: reconcile hook auto-fixes`, and explain the extra commit.
- **Any other file is newly dirty or changed status:** warn and ask what to do.
  Don't stage it. This includes held-back secret files.
- **Unchanged from the baseline:** the user's own unrelated work. Leave it alone
  and don't warn about it.

## 6. Push

Say what is about to happen, then push once for the whole batch:

```text
→ pushing <N> commit(s) to origin/<branch>
```

| Upstream | N | Command |
|----------|---|---------|
| Set | `git rev-list --count @{u}..HEAD` | `git push` |
| Not set | `git rev-list --count HEAD --not --remotes=origin` | `git push -u origin HEAD` |

Use the commands exactly as written; the user's permission rules may match them
literally.

**If the remote rejects it** (non-fast-forward, branch protection), report the
reason and stop.

**If the host blocks it** (permission rule, sandbox, or `PreToolUse` hook), read
[references/push-permissions.md](references/push-permissions.md) and give the fix
that fits. Don't retry, since the answer won't change this session. Don't tell the
user to run `git push` in a terminal either: this skill exists so they don't have
to. Once the setting is fixed, `/commit-push` again pushes the waiting commits.

## 7. Report

- **Success:** the SHA and subject of each commit, that it was pushed, and any
  files held back.
- **A commit failed:** the SHAs created so far (local, not pushed), the failing
  group and its files, the hook's output, and the groups not attempted. Ask the
  user to fix the error and run `/commit-push` again for the rest.
- **Push blocked or rejected:** the SHAs (local), the reason, and the fix.
