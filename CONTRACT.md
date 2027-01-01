# The contract

Everything in this repository depends only on what is written here. Nothing imports or copies code from Hulahoop.

This is a summary of **contract version 1**. The full reference, with every argument and result, is [`docs/MCP.md`](https://github.com/hjkl-io/hulahoop/blob/main/docs/MCP.md) in Hulahoop; when the two disagree, that file is right.

## Connection

- **Transport:** MCP over streamable HTTP.
- **`HULAHOOP_MCP_URL`:** the endpoint's full address, for example `https://hulahoop.example.com/mcp`.
- **`HULAHOOP_MCP_TOKEN`:** sent as `Authorization: Bearer <token>`.
- **Other machines:** Hulahoop listens only on its own machine unless started with `--listen <ip>`.

Use HTTPS or a private network whenever the agent is not on the same machine as Hulahoop: the token crosses that connection.

## Tokens

| Token | Who sets it | What it can touch |
|---|---|---|
| Run token | Hulahoop, for each run | That run and its task. Dead when the run ends. |
| Personal token (`hat_…`) | A person, once | Whatever that person can do in the app, in the workspaces they belong to. |

The endpoint lists only the tools the token may call.

## Tools for a run token

All act on the token's own run and task.

| Tool | What it does |
|---|---|
| `record_verdict` | End the turn with `done`, `approved` or `changes_requested`. The findings stay in the final message. |
| `ask_question` | Stop and ask a person one question. |
| `return_task` | End the turn by returning the task to an agent that had its turn earlier in the same status (`to`: its name, `reason`), because that agent's output (the plan, the tests) must change before this turn can go on. Not for a decision only a person can make: that is `ask_question`. A second return to the same agent in one status is not carried out: the task goes to a person, with the reason as the question. |
| `name_commit` | Give the turn's commit its title. |
| `save_note` | Save a note for later runs (scope, kind, title, body). At most 3 per run. |
| `search_notes` | Search saved notes. |
| `read_task` | The task, its status, its pull request and its plan. |
| `read_comments` | The task's comments, optionally since a time. |
| `list_artifacts`, `read_artifact` | Files attached to the task, its plan, and its project's artifacts. |
| `read_pull_request` | Failing checks and unresolved review comments on the task's pull request. |
| `ask_for_build_room` | Ask for memory before a build, a test run or anything else heavy; it answers `granted`, or `waiting` with the reason, and on `waiting` the agent calls it again at once. |
| `propose_split` | Propose that the work be done as several tasks (`sub_tasks`: in the order they should start, each with its part of the plan; `reason`): only the turn that writes the plan may, a task has at most 8, and nothing is created until a person accepts. |
| `choose_repository` | Choose the repository the task's work belongs in (`repository`, `reason`); offered only while the task has no repository and its project has several. |
| `read_checklist`, `check_item` | Read the checklist of the plan or of the task's description (`list`: `plan` or `task`), and tick one of its items (`list`, `item`: its number); a tick is written when the turn ends with a verdict. |
| `propose_task` | Propose a task for work the turn found and will not do itself (`title`, `body`, `reason`), one per run: when the project has open proposals, the first call files nothing and shows them, and a second call passes `seen`; it is not a task until a person accepts it. |
| `name_branch` | Give the task's pull request branch its whole name (`name`), only where a skill or the repository sets a naming convention. |
| `describe_pull_request` | Give the task's pull request its whole title, its whole description or both (`title`, `description`: at least one), only where a skill or the repository sets a convention. |
| `record_repository` | Record how the repository is set up, for every later run (`environment`, `setup`, `format`: all three each time, a command empty when there is none); a value a person set is kept. |
| `ask_for_folder` | Ask for a folder on the runner's machine that the repository's runs need (`path`, `why`); an owner decides in the Inbox, so a new folder ends the turn as a question. |
| `list_releases`, `preview_release` | Which finished tasks each release holds and which are unreleased, and what a release made now would hold (`repository`: optional, a name; the task's own when left out). |

`record_verdict`, `ask_question`, `return_task`, `name_commit`, `propose_split`, `choose_repository` and `check_item` only record; they take effect when the turn ends (the last three only when it ends with a verdict). A verdict, a question and a return replace one another: among `record_verdict`, `ask_question` and `return_task`, the last call wins.

## Tools for a personal token

| Tool | What it does |
|---|---|
| `updates` | What changed since a given time: tasks that moved, runs that finished, questions waiting, pull requests ready to review. Returns `now`, to pass as the next `since`. |
| `list_projects` | The projects, for naming one in `create_task`. |
| `list_milestones`, `list_agents` | The milestones and the agents of a `workspace`: the ids that `set_milestone` and `set_assignee` take. |
| `list_tasks`, `read_task`, `read_comments` | Browse tasks. A task is named by its key, such as `HUL-39`, or its id. |
| `list_artifacts`, `read_artifact` | List the files of one milestone, project or task (exactly one of `milestone`, `project` and `task`), and read one (`artifact`: its id). |
| `read_checklist` | The checklist of a task's plan or of its description (`task`, `list`: `plan` or `task`). |
| `list_runs` | A task's runs, newest first. |
| `read_agent_activity` | What an agent has been doing, newest first (`agent`: an id or a name). |
| `read_run` | How one run (`run`, its id) ended: its status, the reason when it failed or was stopped, its turns, tokens and cost. |
| `read_costs` | What Cost control shows for a `period` (`today`, `3d`, `7d`, `30d` or `mtd`) and a `workspace`: in total, per day, per project, and per project and day. Every cost is an estimate at API rates, whether or not a subscription paid for it. |
| `read_effort` | What a task and its sub-tasks took (`task`): runs, failed runs, turns, tool calls, tokens and cost, which is an estimate at API rates. |
| `create_task` | Create a task in the backlog. |
| `create_sub_task`, `link_sub_task`, `detach_sub_task`, `reorder_sub_tasks` | Create a sub-task (`task`: the parent, `title`), put an existing task under a parent (`task`: the parent, `sub_task`), take a sub-task out of its parent (`task`), or set the order of a parent's sub-tasks (`task`: the parent, `sub_tasks`: each of them exactly once). |
| `add_after`, `remove_after` | Say that a task comes after another, or that it no longer does (`task`, `after`). |
| `list_proposals`, `accept_proposal`, `dismiss_proposal` | List the tasks agents proposed, file one in the backlog, or dismiss one so the same title is not proposed again (`proposal`: its id, for the last two). |
| `read_split`, `accept_split` | Read the newest split proposed for a task, or accept the open one, which creates its sub-tasks (`task`). |
| `reject_split` | Reject the open split and resume the task, whose next planning turn reads the reason (`task`; `reason` is optional). |
| `plan_again` | Run the planning turn again on a task that has sub-tasks (`task`). |
| `update_task` | Change a task's title and description (`task`, `title`, `body`). |
| `mark_task` | Mark a task in Backlog as good enough to work from, or not (`task`, `as`: `ready` or `unplanned`). |
| `set_milestone` | Set or clear a task's milestone (`task`, `milestone`: an id or `none`). |
| `set_assignee` | Set or clear a task's assignee (`task`, `assignee`: an agent id, `me` or `none`). |
| `comment` | Comment on a task. Mentions act as they do in the app. A comment on a Blocked task starts nothing. |
| `comment_and_resume` | Comment on a Blocked task and resume it in one step (`task`, `body`): the comment is stored, then the task resumes as Resume in the app does, and the agent that starts reads the comment. Refused wherever the plain Resume is not offered; on an agent's question, use `answer_question`. Cannot be undone. |
| `answer_question` | Answer the question a blocked task is waiting on (`task`, `answer`); the agent that asked resumes. A mention in the answer of an agent the task's status names gives that agent the next turn, before the agent that asked. With `send_on: true` the answer is sent on without a turn: the agent that asked gets no run, the answer stays on the task for the next agent, and the task goes where its finished turn would have sent it. |
| `pass_turn` | Say that a turn the decision model stopped was finished, so the task goes on to the next agent (`task`). |
| `answer_lumi`, `ask_person` | Answer the question Lumi left on a task in the Inbox (`task`, `answer`), or leave one there (`task`, `question`), which only Lumi may do. |
| `list_notes`, `archive_note` | Manage saved notes. |
| `save_note` | Save a note (`scope`: `person`, `workspace`, `project` or `repository`; `kind`, `title`, `body`); a project note also needs `project` and a repository note `repository`, and a `person` note is seen only by its owner. |
| `forget_note` | Delete a note for good (`id`). |
| `move_task` | Move a task to another status, where the workflow allows it. May start a run. |
| `cancel_run`, `retry_run` | Stop a task's live run, or start its last failed, timed out or cancelled run again. |
| `set_priority` | Change a task's priority. |
| `abandon_task` | Close a task that will not be done (`task`, `reason`). `move_task` cannot do this. |
| `rerun_failed_checks`, `update_branch` | Run the failed GitHub Actions jobs of a task's pull request again, or merge the base branch into its branch, with the person's own GitHub token (`task`); neither can be undone. |
| `list_routines`, `read_routine` | List the workspace's routines, the prompts Lumi is given daily or weekly, or read one with its newest runs (`routine`: an id or its exact name). |
| `create_routine`, `update_routine` | Make a routine (`name`, `prompt`, `every`: `daily` or `weekly`, `at`: `HH:MM`; a weekly one also needs `weekday`), or change what is given of one (`routine`). |
| `stop_routine`, `start_routine`, `delete_routine` | Stop a routine, start it again, or delete it for good (`routine`). |
| `run_routine` | Fire a routine now, whether it is active or stopped (`routine`); cannot be undone. |
| `set_time_zone` | Set the time zone the workspace's routines run in (`time_zone`: an IANA name); only an owner may. |
| `list_releases`, `preview_release` | Which finished tasks each release of a repository holds and which are unreleased, and what a release made now would hold (`repository`: an id from `list_projects`). |
| `read_release`, `delete_release` | Read or delete a release stored in Hulahoop (`release`: its id). |
| `draft_release`, `update_release` | Store a draft release (`milestone`, `repository`, `version`, `target`: a branch or a commit), or change what is given of one (`release`); no tool publishes, which a person does in the app. |
| `write_release_notes` | Ask Lumi to write the notes of the release `preview_release` describes (`repository`: an id); notes a person wrote are never replaced. |
| `read_decision_model`, `set_decision_bar` | Read which decision model is in use and how sure it must be before Hulahoop acts on a reading, or set how sure (`bar`: 0.50 to 0.99), which only an owner may. |
| `set_issue_sync` | Set how a repository's issues are synced (`repository`: its id, `mode`: `off` or `inbound`, where new issues become Backlog tasks); only an owner may. |

## Rules

- Tools and optional arguments may be added. Tool names, required arguments and result fields are not renamed or removed.
- The endpoint answers one JSON-RPC request per `POST`, with no session and no event stream.
- Inside a run, Hulahoop still reads its text markers for now, and a tool result wins over a marker. The markers are being removed; nothing here relies on them.
