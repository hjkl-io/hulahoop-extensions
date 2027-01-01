"""Checks that the contract, both skill copies and the changelog name the
tools Hulahoop's docs/MCP.md documents. Run it from the repository's root.

Without arguments it checks the files against the checked-in list,
scripts/tools.txt, and prints one line per check.

With `--mcp PATH` it compares that list with a real docs/MCP.md and checks
nothing else. `--write` rewrites the list from that file instead, and
`--server-skill PATH` warns when the server's copy of the skill differs from
this repository's.

Exits 1 when a check or the comparison fails."""

import argparse
import re
import sys
from pathlib import Path

LIST = "scripts/tools.txt"
LIST_HEADER = """# The tools Hulahoop's docs/MCP.md documents, by the kind of token that is served them.
# Refresh: python3 scripts/check_tools.py --mcp <hulahoop>/docs/MCP.md --write
"""
SKILL = "skills/hulahoop/SKILL.md"
SKILL_COPIES = (SKILL, "claude-code/skills/hulahoop/SKILL.md")
KINDS = ("run", "person")
CONTRACT_HEADING = {"run": "Tools for a run token", "person": "Tools for a personal token"}
SKILL_HEADING = {"run": "Inside a Hulahoop run", "person": "In a person's own session"}

# Person tools docs/MCP.md describes under "Routines" without a row in its table.
UNLISTED = ("run_routine",)

failures = []


def check(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        failures.append(what)


def section(text, heading):
    """The lines under a `## heading`, up to the next `## `."""
    match = re.search(r"^## " + re.escape(heading) + r"\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1) if match else ""


def row(table, tool):
    """The table row whose first cell is exactly `tool`."""
    for line in table.splitlines():
        if line.startswith("| `" + tool + "` |"):
            return line
    return ""


def listed():
    """The tools scripts/tools.txt names, by kind."""
    tools = {kind: [] for kind in KINDS}
    for line in Path(LIST).read_text().splitlines():
        if line.startswith("#"):
            continue
        match = re.fullmatch(r"(run|person) ([a-z_]+)", line)
        if not match:
            sys.exit(LIST + ": not `run <name>` or `person <name>`: " + line)
        tools[match.group(1)].append(match.group(2))
    return tools


def documented(mcp_text):
    """The tools docs/MCP.md documents, by kind. Exits 1 when it finds none of
    a kind, so a renamed heading there cannot empty the list quietly."""
    person_table = re.split(r"^### ", section(mcp_text, "Person tools"), maxsplit=1, flags=re.M)[0]
    found = {
        "run": re.findall(r"^### `?([a-z_]+)`?\s*$", section(mcp_text, "Run tools"), re.M),
        "person": re.findall(r"^\| `([a-z_]+)` \|", person_table, re.M),
    }
    for kind in KINDS:
        if not found[kind]:
            sys.exit("no " + kind + " tools found in docs/MCP.md")
    found["person"].extend(UNLISTED)
    return {kind: sorted(set(names)) for kind, names in found.items()}


def compare_list(tools):
    """Prints how scripts/tools.txt differs from the documented `tools`.
    Returns whether it matches."""
    ours = listed()
    differences = []
    for kind in KINDS:
        differences += [
            "missing from " + LIST + ": " + kind + " " + name for name in tools[kind] if name not in ours[kind]
        ]
        differences += ["not in docs/MCP.md: " + kind + " " + name for name in ours[kind] if name not in tools[kind]]
    print("\n".join(differences) or "ok    " + LIST + " matches docs/MCP.md (" + counts(tools) + ")")
    return not differences


def counts(tools):
    return ", ".join(str(len(tools[kind])) + " " + kind for kind in KINDS)


def write_list(tools):
    lines = [kind + " " + name + "\n" for kind in KINDS for name in tools[kind]]
    Path(LIST).write_text(LIST_HEADER + "".join(lines))
    print("wrote " + LIST + " (" + counts(tools) + ")")


def warn_when_server_skill_differs(path):
    if Path(path).read_bytes() != Path(SKILL).read_bytes():
        print(
            "::warning::the server's copy of the skill differs from upstream; copy it and re-pin it in"
            " crates/server/src/skills/tests/tools_contract.rs"
        )


def check_all(path, kind, tools, problems):
    """One FAIL line per problem, or one ok line when there is none."""
    for problem in problems:
        check(False, path + ": " + problem)
    if not problems:
        check(True, path + ": all " + str(len(tools[kind])) + " " + kind + " tools")


def check_contract_names(tools):
    contract = Path("CONTRACT.md").read_text()
    for kind in KINDS:
        heading = CONTRACT_HEADING[kind]
        rows = [line for line in section(contract, heading).splitlines() if line.startswith("| `")]
        names = [name for line in rows for name in re.findall(r"`([a-z_]+)`", line.split("|")[1])]
        problems = ["no `" + t + "` row under \"" + heading + "\"" for t in tools[kind] if t not in names]
        problems += [
            "names a tool docs/MCP.md does not document for a " + kind + ": `" + name + "`"
            for name in names
            if name not in tools[kind]
        ]
        check_all("CONTRACT.md", kind, tools, problems)


def check_skill_names(path, tools):
    skill = Path(path).read_text()
    for kind, other in (KINDS, KINDS[::-1]):
        heading = SKILL_HEADING[kind]
        words = set(re.findall(r"`([a-z_]+)`", section(skill, heading)))
        problems = ["\"" + heading + "\" does not name `" + t + "`" for t in tools[kind] if t not in words]
        problems += [
            "\"" + heading + "\" names `" + word + "`, which is not served to a " + kind
            for word in sorted(words)
            if word in tools[other] and word not in tools[kind]
        ]
        check_all(path, kind, tools, problems)


def check_guidance():
    """What the files say about returning a task, sending an answer on and
    commenting while resuming, and the changelog's entries."""
    contract = open("CONTRACT.md").read()
    run_tools = section(contract, "Tools for a run token")
    person_tools = section(contract, "Tools for a personal token")

    ret = row(run_tools, "return_task")
    check(ret != "", "CONTRACT.md: a `return_task` row among the run tools")
    check("`to`" in ret and "`reason`" in ret, "CONTRACT.md: the `return_task` row names `to` and `reason`")
    check("`ask_question`" in ret, "CONTRACT.md: the `return_task` row sends a person's decision to `ask_question`")

    record = next((l for l in run_tools.splitlines() if "only record" in l), "")
    check(
        "`return_task`" in record and "last call wins" in run_tools,
        "CONTRACT.md: `return_task` only records, and among a verdict, a question and a return the last call wins",
    )

    answer = row(person_tools, "answer_question")
    check("`send_on" in answer, "CONTRACT.md: the `answer_question` row names `send_on`")
    check("mention" in answer.lower(), "CONTRACT.md: the `answer_question` row gives the mention rule")
    check(row(person_tools, "comment_and_resume") != "", "CONTRACT.md: a `comment_and_resume` row among the person tools")

    for path in SKILL_COPIES:
        skill = open(path).read()
        in_run = section(skill, "Inside a Hulahoop run")
        bullet = next((l for l in in_run.splitlines() if l.startswith("- ") and "`return_task`" in l), "")
        check(bullet != "", path + ": a bullet under \"Inside a Hulahoop run\" says when to call `return_task`")
        check("`ask_question`" in bullet, path + ": that bullet says a person's decision is `ask_question`")
        person = section(skill, "In a person's own session")
        for tool in ("send_on", "comment_and_resume"):
            check("`" + tool in person, path + ": the person's session names `" + tool + "`")

    changelog = section(open("CHANGELOG.md").read(), "0.1.0 (unreleased)")
    check(
        all("`" + t in changelog for t in ("return_task", "send_on", "comment_and_resume")),
        "CHANGELOG.md: an entry naming `return_task`, `send_on` and `comment_and_resume`",
    )
    check(
        all("`" + t + "`" in changelog for t in ("ask_for_build_room", "propose_split", "read_split", "read_effort")),
        "CHANGELOG.md: an entry naming `ask_for_build_room`, `propose_split`, `read_split` and `read_effort`",
    )


def check_files():
    """Returns whether the contract, both skill copies and the changelog pass."""
    tools = listed()
    check_guidance()
    check_contract_names(tools)
    for path in SKILL_COPIES:
        check_skill_names(path, tools)
    if failures:
        print(str(len(failures)) + " check(s) failed", file=sys.stderr)
    return not failures


def arguments():
    parser = argparse.ArgumentParser(description="Check that the files name every tool Hulahoop documents.")
    parser.add_argument("--mcp", metavar="PATH", help="compare " + LIST + " with this docs/MCP.md, and check nothing else")
    parser.add_argument("--write", action="store_true", help="with --mcp: rewrite the list instead of comparing it")
    parser.add_argument("--server-skill", metavar="PATH", help="with --mcp: warn when this copy of the skill differs")
    args = parser.parse_args()
    if not args.mcp and (args.write or args.server_skill):
        parser.error("--write and --server-skill need --mcp")
    return args


def main():
    args = arguments()
    if not args.mcp:
        return check_files()
    tools = documented(Path(args.mcp).read_text())
    if args.server_skill:
        warn_when_server_skill_differs(args.server_skill)
    if args.write:
        write_list(tools)
        return True
    return compare_list(tools)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
