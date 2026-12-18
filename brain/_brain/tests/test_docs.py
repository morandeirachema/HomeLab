"""Tests that keep the documentation in step with the engine. No Ollama, no network, no vault notes.

They read the repository itself: the docs, the rulebook, the playbooks and their wrappers, and the
command line and defaults of brain.py. A failure names the file to fix.

Run from the vault root:  python3 -m unittest discover -s _brain/tests -v
"""
import os
import re
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
os.environ.setdefault("BRAIN_VAULT", tempfile.mkdtemp(prefix="brain-docs-test-"))  # never the real vault
sys.path.insert(0, str(ROOT / "_brain"))
import brain  # noqa: E402

# the documentation, not the vault notes: those are the user's and may link anywhere
DOCS = sorted([ROOT / "README.md", ROOT / "AGENTS.md", ROOT / "CLAUDE.md", *(ROOT / "_brain").rglob("*.md"),
               *(ROOT / "reports").glob("*.md"), *(ROOT / ".claude").rglob("*.md"), *(ROOT / ".agents").rglob("*.md")])
ENGINE = (ROOT / "_brain" / "docs" / "engine.md").read_text()
AGENTS = (ROOT / "AGENTS.md").read_text()
PLAYBOOKS = sorted(p.stem for p in (ROOT / "_brain" / "playbooks").glob("*.md"))
# the folder the docs assume the vault lives in (~/Notes); backup archives are named after it
FOLDER = "Notes"
# the HomeLab checkout, ~/code/HomeLab, which the docs name too
CHECKOUT = "HomeLab"
# commands the rulebook leaves out on purpose
NOT_FOR_AGENTS = {
    "restore": "hard rule 10: restoring is the user's call",
    "dashboard": "the engine refreshes the block every pass; agents must not edit it",
}


def rel(p):
    return p.relative_to(ROOT).as_posix()


def without_code(text):
    return re.sub(r"`[^`\n]*`", "", re.sub(r"```.*?```", "", text, flags=re.S))


def anchors(path):
    """Heading slugs as GitHub makes them, plus explicit <a id="…"> targets."""
    out = set()
    for line in path.read_text().splitlines():
        m = re.match(r"#{1,6}\s+(.*)", line)
        if m:
            out.add(re.sub(r"[^\w\- ]", "", m.group(1).strip().lower()).replace(" ", "-"))
        out.update(re.findall(r'<a id="([^"]+)"', line))
    return out


def commands():
    """{name: [option strings]} from the real command line."""
    sub = next(a for a in brain.parser()._actions if a.__class__.__name__ == "_SubParsersAction")
    return {name: [o for a in p._actions for o in a.option_strings if o not in ("-h", "--help")]
            for name, p in sub.choices.items()}


class Links(unittest.TestCase):
    def test_every_relative_link_and_anchor_resolves(self):
        bad = []
        for doc in DOCS:
            for target in re.findall(r"\]\(([^)\s]+)\)", without_code(doc.read_text())):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                path, _, frag = target.partition("#")
                dest = (doc.parent / urllib.parse.unquote(path)).resolve() if path else doc
                if not dest.exists():
                    bad.append(f"{rel(doc)}: {target} (no such file)")
                elif frag and dest.suffix == ".md" and frag not in anchors(dest):
                    bad.append(f"{rel(doc)}: {target} (no such heading)")
        self.assertEqual(bad, [])

    def test_readme_lists_every_doc(self):
        readme = (ROOT / "README.md").read_text()
        missing = [p.name for p in (ROOT / "_brain" / "docs").glob("*.md") if f"_brain/docs/{p.name}" not in readme]
        self.assertEqual(missing, [], "add these to the Documentation table in README.md")


class CommandReference(unittest.TestCase):
    def test_every_command_and_option_is_in_the_engine_reference(self):
        for name, options in commands().items():
            self.assertTrue(re.search(rf"(?m)^\|[^|\n]*`{re.escape(name)}\b", ENGINE), f"engine.md has no row for `{name}`")
            for option in options:
                self.assertTrue(option in ENGINE, f"engine.md does not mention `{name} {option}`")

    def test_the_rulebook_lists_every_command_an_agent_may_use(self):
        table = "\n".join(line for line in AGENTS.splitlines() if line.startswith("| `./brain"))
        for name in commands():
            if name not in NOT_FOR_AGENTS:
                self.assertRegex(table, rf"`(\./brain )?{re.escape(name)}\b", f"AGENTS.md has no row for `{name}`")

    def test_every_config_key_is_documented(self):
        keys = [k for k in brain.DEFAULTS if k != "backup"] + [f"backup.{k}" for k in brain.DEFAULTS["backup"]]
        for key in keys:
            short = key.split(".")[-1]
            self.assertTrue(f"`{key}`" in ENGINE or f"`{short}`" in ENGINE, f"engine.md does not document `{key}`")

    def test_shipped_config_matches_the_defaults(self):
        import json
        shipped = json.loads((ROOT / "_brain" / "config.json").read_text())
        unknown = [k for k in shipped if k not in brain.DEFAULTS]
        unknown += [f"backup.{k}" for k in shipped.get("backup", {}) if k not in brain.DEFAULTS["backup"]]
        self.assertEqual(unknown, [], "config.json has keys the engine does not read")


    def test_the_engine_reference_shows_the_real_defaults(self):
        def shown(v):
            return "true" if v is True else "false" if v is False else '""' if v == "" else str(v)
        defaults = {**{k: v for k, v in brain.DEFAULTS.items() if k != "backup"},
                    **{f"backup.{k}": v for k, v in brain.DEFAULTS["backup"].items()}}
        wrong = []
        for key, value in re.findall(r"(?m)^\| `([\w.]+)` \| `([^`]*)` \|", ENGINE):
            if key in defaults and value != shown(defaults[key]):
                wrong.append(f"{key}: engine.md says {value}, brain.py says {shown(defaults[key])}")
        self.assertEqual(wrong, [])


class Setup(unittest.TestCase):
    def test_setup_commands_pull_the_configured_models(self):
        import json
        shipped = json.loads((ROOT / "_brain" / "config.json").read_text())
        for doc in (ROOT / "README.md", ROOT / "_brain" / "docs" / "setup.md"):
            for role in ("chat_model", "embed_model"):
                self.assertIn(f"ollama pull {shipped[role]}", doc.read_text(), f"{rel(doc)} must pull the {role} in config.json")
        # What the Mac mini's bootstrap.sh actually pulls: one tag per line, comments after #.
        models = ROOT.parent / "mac-mini" / "models.txt"
        if models.exists():
            tags = {line.split("#")[0].strip() for line in models.read_text().splitlines()} - {""}
            self.assertEqual(tags, {shipped["chat_model"], shipped["embed_model"]},
                             "mac-mini/models.txt must pull exactly chat_model and embed_model from config.json")

    def test_docs_name_the_vault_folder_as_it_is(self):
        """Shell aliases, restore steps and archive names break when the folder name is wrong."""
        pattern = r"(?:~|\$HOME)/code/(\w+)|\b(\w+)-(?:YYYYMMDD|\d{8})-"
        for doc in DOCS:
            if doc.name != "gaps.md":
                names = {a or b for a, b in re.findall(pattern, doc.read_text())} - {FOLDER, CHECKOUT}
                self.assertEqual(names, set(), f"{rel(doc)} names the vault folder {names}, not {FOLDER}")


class Playbooks(unittest.TestCase):
    def test_every_playbook_has_both_entry_points_with_the_same_description(self):
        for name in PLAYBOOKS:
            claude = ROOT / ".claude" / "commands" / f"{name}.md"
            skill = ROOT / ".agents" / "skills" / name / "SKILL.md"
            for wrapper in (claude, skill):
                self.assertTrue(wrapper.exists(), f"missing {rel(wrapper)}")
                self.assertTrue(f"_brain/playbooks/{name}.md" in wrapper.read_text(), f"{rel(wrapper)} must point at the playbook")
            describe = [re.search(r"^description: (.+)$", w.read_text(), re.M).group(1) for w in (claude, skill)]
            self.assertEqual(describe[0], describe[1], f"{name}: the two descriptions differ")
            self.assertRegex(skill.read_text(), rf"(?m)^name: {name}$")

    def test_no_entry_point_without_a_playbook(self):
        wrappers = {p.stem for p in (ROOT / ".claude" / "commands").glob("*.md")}
        wrappers |= {p.name for p in (ROOT / ".agents" / "skills").iterdir() if p.is_dir()}
        self.assertEqual(sorted(wrappers - set(PLAYBOOKS)), [])

    def test_rulebook_and_claude_md_name_every_playbook(self):
        claude_md = (ROOT / "CLAUDE.md").read_text()
        for name in PLAYBOOKS:
            self.assertTrue(f"`{name}`" in AGENTS, f"AGENTS.md does not list the {name} playbook")
            self.assertTrue(f"`/{name}`" in claude_md, f"CLAUDE.md does not list /{name}")

    def test_playbooks_that_change_several_notes_pause_and_resume(self):
        for name in PLAYBOOKS:
            text = (ROOT / "_brain" / "playbooks" / f"{name}.md").read_text()
            if "./brain mv" in text or "./brain sync" in text:
                self.assertTrue("./brain pause" in text, f"{name}: hard rule 7 wants a pause before batch edits")
                self.assertTrue("./brain resume" in text, f"{name}: a pause must end with resume")


class NoStaleFacts(unittest.TestCase):
    def test_docs_do_not_hard_code_the_number_of_tests(self):
        """Counts go stale with every new test. gaps.md is a history and may say how many there were."""
        for doc in DOCS:
            if doc.name != "gaps.md":
                m = re.search(r"\b\d+ (?:[a-z]+ )?tests\b", without_code(doc.read_text()))
                self.assertIsNone(m, f"{rel(doc)} says {m and m.group(0)!r}; describe the tests instead")


if __name__ == "__main__":
    unittest.main()
