# my-claude-code

Personal [Claude Code](https://docs.anthropic.com/en/docs/claude-code) extensions for macOS — skills that extend the CLI agent.

## Components

### Skills

- **[commit-push](skills/commit-push/SKILL.md)** — Commit and push with Angular-style messages
  - Stages relevant files, drafts an Angular-style `type(scope): subject` commit message, and pushes
  - Interactive file selection with `--select` / `-i`: numbered list of changed/untracked files to pick from
  - Proposes separate commits when changes span several scopes; `--single` overrides
  - Holds back likely secrets
  - Handles pre-commit hook failures with automatic fix-and-retry

- **[spring-init](skills/spring-init/SKILL.md)** — Initialize Spring Boot projects via Spring Initializr
  - Sensible defaults (Gradle-Kotlin, Kotlin, latest stable Boot, newest Java it supports); asks only what the request leaves open
  - Dry-runs the settings against start.spring.io before generating
  - Dependency selection by category from the full Spring Initializr catalog
  - Uses the `spring` CLI (sdkman) for project generation

- **[clippings-to-inbox](skills/clippings-to-inbox/SKILL.md)** — Move web clippings to inbox with kebab-case filenames
  - Converts Obsidian `Clippings/*.md` filenames to kebab-case with Unicode-aware normalization
  - Optionally generates and inserts summary callouts before moving
  - Handles filename conflicts with auto-incrementing suffixes

## Quick Start

### Prerequisites

- macOS
- Python 3

### Install

```bash
make install        # install all skills
make install-skills # copy skills to ~/.agents/skills/, symlink from ~/.claude and ~/.codex
```

`make install-skills` auto-discovers all directories under `skills/`, copies them to `~/.agents/skills/`, and creates symlinks in `~/.claude/skills/` and `~/.codex/skills/`. The copy in `~/.agents/skills/` is standalone — the source repo can be relocated without breaking installed skills.

### Uninstall

```bash
make uninstall              # uninstall all skills
make uninstall-skills       # remove installed skills from all locations
```

## Development

- Component docs: [commit-push SKILL.md](skills/commit-push/SKILL.md), [spring-init SKILL.md](skills/spring-init/SKILL.md), [clippings-to-inbox SKILL.md](skills/clippings-to-inbox/SKILL.md)

## License

MIT
