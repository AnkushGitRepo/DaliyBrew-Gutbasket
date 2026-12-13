.PHONY: agents-sync agents-check

agents-sync:
	bash scripts/sync-agent-skills.sh

agents-check:
	bash scripts/check-agent-setup.sh
