"""Tests for scripts/check_tools.py and the files it reads.

Run all: python3 scripts/test_check_tools.py
Run one: python3 scripts/test_check_tools.py Drift.test_write_gives_the_exact_shape

Every test works on a scratch copy of the repository. Set HULAHOOP_MCP_MD to
the path of Hulahoop's real docs/MCP.md to compare scripts/tools.txt with it
too; without it that one test is skipped, because the file is in another
repository.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIST = "scripts/tools.txt"
SKILLS = ("skills/hulahoop/SKILL.md", "claude-code/skills/hulahoop/SKILL.md")
CONTRACT_HEADING = {"run": "Tools for a run token", "person": "Tools for a personal token"}
SKILL_HEADING = {"run": "Inside a Hulahoop run", "person": "In a person's own session"}

# A small docs/MCP.md with the real one's traps: a heading without backticks,
# tables outside the first person table, and a sub-heading among the person
# tools. Names are out of order on purpose.
DOCS = """# The MCP server

### Undo

| Tool | Undo |
| --- | --- |
| `undo_only` | nothing |

## Run tools

### `zeta_run`

| Argument | Type |
| --- | --- |
| `verdict` | string |

### alpha_run

### Two words

## Person tools

| Tool | Arguments |
| --- | --- |
| `walk` | none |
| `browse` | **`task`** |

### `browse`

| Tool | Arguments |
| --- | --- |
| `later_table` | none |

## Turn results

### `not_a_tool`
"""

WRITTEN = """# The tools Hulahoop's docs/MCP.md documents, by the kind of token that is served them.
# Refresh: python3 scripts/check_tools.py --mcp <hulahoop>/docs/MCP.md --write
run alpha_run
run zeta_run
person browse
person run_routine
person walk
"""


def section(text, heading):
    match = re.search(r"^## " + re.escape(heading) + r"\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1) if match else ""


def first_cells(table):
    """The tool names in the first cell of each row."""
    cells = [line.split("|")[1] for line in table.splitlines() if line.startswith("| `")]
    return [name for cell in cells for name in re.findall(r"`([a-z_]+)`", cell)]


class Scratch(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "repo"
        shutil.copytree(
            ROOT,
            self.root,
            ignore=shutil.ignore_patterns(".git", ".jj", ".direnv", ".hulahoop*", "__pycache__"),
        )
        self.docs = Path(temp.name) / "MCP.md"
        self.docs.write_text(DOCS)

    def read(self, path):
        return (self.root / path).read_text()

    def write(self, path, text):
        (self.root / path).write_text(text)

    def run_check(self, *args):
        """The exit code, and standard output and error together."""
        done = subprocess.run(
            [sys.executable, "scripts/check_tools.py", *map(str, args)],
            cwd=self.root,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        return done.returncode, done.stdout

    def listed(self):
        self.assertTrue((self.root / LIST).is_file(), LIST + " does not exist")
        kinds = {"run": [], "person": []}
        for line in self.read(LIST).splitlines():
            if not line.startswith("#"):
                kind, name = line.split(" ")
                kinds[kind].append(name)
        return kinds

    def assert_passes(self):
        code, out = self.run_check()
        self.assertEqual(code, 0, out)
        return out

    def assert_fails_naming(self, path, tool, says=""):
        code, out = self.run_check()
        self.assertEqual(code, 1, out)
        lines = [
            line
            for line in out.splitlines()
            if line.startswith("FAIL") and path in line and re.search(r"\b" + tool + r"\b", line) and says in line
        ]
        self.assertTrue(lines, "no FAIL line for " + path + " names " + tool + ":\n" + out)


class Drift(Scratch):
    """`--mcp`: the list against docs/MCP.md."""

    def test_write_gives_the_exact_shape(self):
        code, out = self.run_check("--mcp", self.docs, "--write")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / LIST).is_file(), LIST + " was not written")
        self.assertEqual(self.read(LIST), WRITTEN)

    def test_run_routine_is_not_doubled_once_it_has_a_row(self):
        self.docs.write_text(DOCS.replace("| `walk` | none |\n", "| `walk` | none |\n| `run_routine` | none |\n"))
        code, out = self.run_check("--mcp", self.docs, "--write")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / LIST).is_file(), LIST + " was not written")
        self.assertEqual(self.read(LIST), WRITTEN)

    def test_an_equal_list_passes_and_nothing_else_is_checked(self):
        self.write(LIST, WRITTEN)
        self.write("CONTRACT.md", "")
        code, out = self.run_check("--mcp", self.docs)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.strip(), "ok    scripts/tools.txt matches docs/MCP.md (2 run, 3 person)")

    def test_each_difference_is_named(self):
        self.write(LIST, WRITTEN.replace("run zeta_run\n", "").replace("person walk\n", "person stale\n"))
        before = self.read(LIST)
        code, out = self.run_check("--mcp", self.docs)
        self.assertEqual(code, 1, out)
        self.assertIn("missing from scripts/tools.txt: run zeta_run", out)
        self.assertIn("missing from scripts/tools.txt: person walk", out)
        self.assertIn("not in docs/MCP.md: person stale", out)
        self.assertEqual(self.read(LIST), before, "--mcp alone must not write")

    def test_docs_that_parse_empty_fail_and_write_nothing(self):
        for kind, heading in (("run", "## Run tools"), ("person", "## Person tools")):
            with self.subTest(kind=kind):
                self.write(LIST, WRITTEN)
                self.docs.write_text(DOCS.replace(heading, "## Renamed"))
                for flags in ((), ("--write",)):
                    code, out = self.run_check("--mcp", self.docs, *flags)
                    self.assertEqual(code, 1, out)
                    self.assertIn("no " + kind + " tools found", out)
                self.assertEqual(self.read(LIST), WRITTEN)

    def test_a_differing_server_skill_warns_and_never_fails(self):
        self.write(LIST, WRITTEN)
        server = self.root / "server.md"
        warning = "::warning::the server's copy of the skill differs from upstream"

        server.write_bytes((self.root / SKILLS[0]).read_bytes() + b"\n")
        code, out = self.run_check("--mcp", self.docs, "--server-skill", server)
        self.assertEqual(code, 0, out)
        self.assertIn(warning, out)

        server.write_bytes((self.root / SKILLS[0]).read_bytes())
        code, out = self.run_check("--mcp", self.docs, "--server-skill", server)
        self.assertEqual(code, 0, out)
        self.assertNotIn("::warning::", out)

    def test_write_and_server_skill_need_mcp(self):
        for flags in (("--write",), ("--server-skill", SKILLS[0])):
            with self.subTest(flags=flags):
                code, out = self.run_check(*flags)
                self.assertEqual(code, 2, out)
                self.assertIn("usage:", out)

    def test_the_list_matches_the_real_docs(self):
        real = os.environ.get("HULAHOOP_MCP_MD")
        if not real:
            self.skipTest("HULAHOOP_MCP_MD is not set")
        code, out = self.run_check("--mcp", Path(real).resolve())
        self.assertEqual(code, 0, out)
        self.assertIn("ok    scripts/tools.txt matches docs/MCP.md", out)


class Check(Scratch):
    """No arguments: the contract, both skill copies and the changelog."""

    def test_the_repository_passes_with_a_line_per_file_and_kind(self):
        tools = self.listed()
        out = self.assert_passes()
        for path in ("CONTRACT.md", *SKILLS):
            for kind in ("run", "person"):
                self.assertIn("ok    %s: all %d %s tools" % (path, len(tools[kind]), kind), out)

    def test_a_malformed_list_line_is_named(self):
        self.listed()
        self.write(LIST, self.read(LIST) + "robot do_things\n")
        code, out = self.run_check()
        self.assertEqual(code, 1, out)
        self.assertIn("robot do_things", out)

    def test_a_contract_row_removed_is_named(self):
        self.assert_passes()
        whole = self.read("CONTRACT.md")
        for kind, tool in (("run", "check_item"), ("person", "read_effort"), ("person", "save_note")):
            with self.subTest(kind=kind, tool=tool):
                table = section(whole, CONTRACT_HEADING[kind])
                rows = [l for l in table.splitlines() if tool in first_cells(l)]
                self.assertEqual(len(rows), 1, rows)
                self.write("CONTRACT.md", whole.replace(table, table.replace(rows[0] + "\n", "")))
                self.assert_fails_naming("CONTRACT.md", tool)

    def test_a_tool_removed_from_either_skill_copy_is_named(self):
        self.assert_passes()
        for path in SKILLS:
            whole = self.read(path)
            for kind, tool in (("run", "ask_for_build_room"), ("person", "read_split"), ("person", "read_checklist")):
                with self.subTest(path=path, tool=tool):
                    part = section(whole, SKILL_HEADING[kind])
                    self.assertIn("`" + tool + "`", part)
                    self.write(path, whole.replace(part, part.replace("`" + tool + "`", "it")))
                    self.assert_fails_naming(path, tool)
            self.write(path, whole)

    def test_a_contract_tool_the_list_lacks_for_that_kind_fails(self):
        self.assert_passes()
        whole = self.read("CONTRACT.md")
        for tool in ("made_up_tool", "check_item"):
            with self.subTest(tool=tool):
                table = section(whole, CONTRACT_HEADING["person"])
                self.write("CONTRACT.md", whole.replace(table, table.rstrip("\n") + "\n| `" + tool + "` | No. |\n\n"))
                self.assert_fails_naming("CONTRACT.md", tool, "names a tool docs/MCP.md does not document")

    def test_a_skill_tool_of_the_other_kind_fails(self):
        self.assert_passes()
        for path in SKILLS:
            whole = self.read(path)
            for kind, tool, says in (
                ("person", "check_item", "which is not served to a person"),
                ("run", "read_effort", "which is not served to a run"),
            ):
                with self.subTest(path=path, tool=tool):
                    heading = "## " + SKILL_HEADING[kind] + "\n"
                    self.write(path, whole.replace(heading, heading + "\n- Call `" + tool + "`.\n"))
                    self.assert_fails_naming(path, tool, says)
            self.write(path, whole)

    def test_the_changelog_entry_is_required(self):
        self.assert_passes()
        whole = self.read("CHANGELOG.md")
        for tool in ("ask_for_build_room", "propose_split", "read_split", "read_effort"):
            with self.subTest(tool=tool):
                self.write("CHANGELOG.md", whole.replace("`" + tool + "`", "it"))
                code, out = self.run_check()
                self.assertEqual(code, 1, out)
                self.assertRegex(out, r"(?m)^FAIL .*CHANGELOG\.md")


class Files(Scratch):
    """The files themselves, read without the script under test."""

    def test_the_contract_has_exactly_the_listed_tools(self):
        tools = self.listed()
        contract = self.read("CONTRACT.md")
        for kind, heading in CONTRACT_HEADING.items():
            with self.subTest(kind=kind):
                self.assertEqual(sorted(first_cells(section(contract, heading))), tools[kind])

    def test_the_skill_names_every_listed_tool_in_its_section(self):
        tools = self.listed()
        for path in SKILLS:
            for kind, other in (("run", "person"), ("person", "run")):
                with self.subTest(path=path, kind=kind):
                    words = set(re.findall(r"`([a-z_]+)`", section(self.read(path), SKILL_HEADING[kind])))
                    self.assertEqual(set(tools[kind]) - words, set(), "not named")
                    self.assertEqual(words & (set(tools[other]) - set(tools[kind])), set(), "not served here")

    def test_the_contract_says_which_tools_only_record(self):
        run = section(self.read("CONTRACT.md"), CONTRACT_HEADING["run"])
        line = next((l for l in run.splitlines() if "only record" in l), "")
        for tool in (
            "record_verdict", "ask_question", "return_task", "name_commit",
            "propose_split", "choose_repository", "check_item",
        ):
            with self.subTest(tool=tool):
                self.assertIn("`" + tool + "`", line)

    def test_ci_compares_the_list_with_hulahoop(self):
        ci = self.read(".github/workflows/ci.yml")
        jobs = ci[ci.index("\njobs:\n"):]
        self.assertIn(
            "  check:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n"
            "      - name: check\n        run: bash scripts/check.sh\n",
            jobs,
            "the check job changed",
        )
        match = re.search(r"^  drift:\n((?:    .*\n|\s*\n)+)", jobs + "\n", re.M)
        self.assertIsNotNone(match, "no drift job")
        drift = match.group(1)
        self.assertRegex(drift, r"repository: hjkl-io/hulahoop\s")
        self.assertRegex(drift, r"path: hulahoop\s")
        self.assertIn(
            "python3 scripts/check_tools.py --mcp hulahoop/docs/MCP.md"
            " --server-skill hulahoop/crates/server/skills/hulahoop.md",
            drift,
        )
        triggers = ci[: ci.index("\njobs:\n")]
        self.assertIn("schedule:", triggers)
        self.assertIn("workflow_dispatch", triggers)

    def test_the_readme_says_how_to_refresh_the_list(self):
        readme = self.read("README.md")
        self.assertIn("`scripts/tools.txt`", readme)
        self.assertIn("python3 scripts/check_tools.py --mcp <hulahoop>/docs/MCP.md", readme)
        self.assertIn("--write", readme)


if __name__ == "__main__":
    unittest.main()
