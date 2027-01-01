# Changelog

## 0.1.0 (unreleased)

- First layout: the shared `hulahoop` skill, the Claude Code plugin, the Pi package and the Maki settings.
- Tool names and guidance follow contract version 1, as Hulahoop's `docs/MCP.md` documents it.
- Guidance for the steering tools (`move_task`, `cancel_run`, `retry_run`, `set_priority`): only on the person's explicit request.
- The contract and the skill name the eight newer person tools: `update_task`, `set_milestone`, `set_assignee`, `abandon_task`, `list_milestones`, `list_agents`, `read_run` and `read_costs`. Editing waits for a yes, abandoning only on the person's explicit request, and every reported cost is said to be an estimate at API rates.
- The contract and the skill name `return_task` (an agent returns the task to an earlier agent in its status; a person's decision is still `ask_question`), `answer_question`'s `send_on` and its mention rule, and `comment_and_resume`.
- The contract and the skill name every tool `docs/MCP.md` documents. New in a run: `ask_for_build_room`, `propose_split`, the checklist (`read_checklist`, `check_item`), `propose_task` and the tools for the repository, the branch and the pull request. New for a person: the split tools (`read_split`, `accept_split`, `reject_split`, `plan_again`), `read_effort`, and the tools for proposals, sub-tasks, routines and releases. The check now reads the names from `scripts/tools.txt`, which `check_tools.py --mcp` compares with `docs/MCP.md`.
