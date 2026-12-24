# When Claude Code blocks `git push`

The commits are safe on the local branch. Find out what blocked the push, because
the two causes have different fixes.

## Blocked by a hook

The error mentions a hook, `PreToolUse`, or a specific hook command. Allow rules
don't help, because hooks run separately from them. Pass on the hook's message and
point the user to `hooks.PreToolUse` in the project's `.claude/settings.json` or
in `~/.claude/settings.json`, to narrow or remove the matcher that rejects
`git push`. Don't suggest an allow rule here.

A hook may be there on purpose, such as a repository policy. Describe it and leave
the decision to the user.

## Blocked by permissions or a sandbox

The error mentions permission, an allow rule, or the sandbox, and no hook. Show
these entries to **add** to the existing `permissions.allow` array in
`~/.claude/settings.json` (all projects) or `.claude/settings.json` (this one):

```json
"Bash(git push)",
"Bash(git push -u origin HEAD)"
```

These are exact matches, so they allow the two commands this skill runs and
nothing else. Force pushes and deletes still prompt.

Show them as entries to merge, not as a whole file: pasting a complete
`{ "permissions": ... }` object over an existing file would erase its other
settings.

If the user wants every push form allowed, `"Bash(git push *)"` does that, but it
includes force pushes and deletes. Those can be put back behind a prompt with
`permissions.ask` rules, which take precedence over allow rules:

```json
"Bash(git push *--force*)",
"Bash(git push -f*)",
"Bash(git push * -f*)",
"Bash(git push *--delete*)"
```

Rules match command text, so this is a guard against accidents, not a security
boundary: `git push origin :branch` also deletes, and `git -C . push` matches none
of them. The two exact entries are the safer choice.

## Cause unclear

Show the two exact entries, and add that if the push is still blocked afterwards,
a `PreToolUse` hook may be rejecting it.
