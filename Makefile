# Installs and uninstalls the skills in this repo.

.PHONY: all install install-skills list-skills uninstall uninstall-skills

SKILLS_DIR := skills
SKILLS_EXCLUDE := clippings-to-inbox
SKILLS := $(filter-out $(SKILLS_EXCLUDE),$(notdir $(patsubst %/,%,$(wildcard $(SKILLS_DIR)/*/))))
AGENTS_SKILLS_DIR := $(HOME)/.agents/skills
CLAUDE_SKILLS_DIR := $(HOME)/.claude/skills
CODEX_SKILLS_DIR  := $(HOME)/.codex/skills

all:
	@echo "Targets: install, uninstall"

install: install-skills

install-skills:
	@mkdir -p "$(AGENTS_SKILLS_DIR)" "$(CLAUDE_SKILLS_DIR)" "$(CODEX_SKILLS_DIR)"
	@set -e; \
	for skill in $(SKILLS); do \
		rm -rf "$(AGENTS_SKILLS_DIR)/$$skill"; \
		cp -R "$(CURDIR)/$(SKILLS_DIR)/$$skill" "$(AGENTS_SKILLS_DIR)/$$skill"; \
		resolved=$$(cd "$(AGENTS_SKILLS_DIR)/$$skill" && pwd -P); \
		rm -rf "$(CLAUDE_SKILLS_DIR)/$$skill"; \
		ln -sfn "$$resolved" "$(CLAUDE_SKILLS_DIR)/$$skill"; \
		rm -rf "$(CODEX_SKILLS_DIR)/$$skill"; \
		ln -sfn "$$resolved" "$(CODEX_SKILLS_DIR)/$$skill"; \
	done

list-skills:
	@printf '%s\n' $(SKILLS)

uninstall: uninstall-skills

uninstall-skills:
	@set -e; \
	for skill in $(SKILLS); do \
		rm -rf "$(AGENTS_SKILLS_DIR)/$$skill"; \
		rm -rf "$(CLAUDE_SKILLS_DIR)/$$skill"; \
		rm -rf "$(CODEX_SKILLS_DIR)/$$skill"; \
	done
