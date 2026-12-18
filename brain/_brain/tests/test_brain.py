"""Tests for the engine. No Ollama needed: the model calls are stubbed or pointed at a dead port.

Run from the vault root:  python3 -m unittest discover -s _brain/tests -v
"""
import contextlib
import datetime as dt
import gc
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
import warnings
from pathlib import Path
from unittest import mock

TMP = Path(tempfile.mkdtemp(prefix="brain-test-")).resolve()
os.environ["BRAIN_VAULT"] = str(TMP)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import brain  # noqa: E402

brain.VAULT, brain.STATE = TMP, TMP / ".brain"  # also when another test module imported brain first
brain.CFG["ollama_url"] = "http://127.0.0.1:9"  # nothing listens here
brain.log = lambda msg: None
STAGE = Path(tempfile.mkdtemp(prefix="brain-stage-")).resolve()  # staging and a pretend NAS, outside the vault
brain.KEYCHAIN_SERVICE = "obsidiania-backup-unit-tests"         # never read a real passphrase


def note(path, text):
    p = TMP / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


class Base(unittest.TestCase):
    def setUp(self):
        for child in TMP.iterdir():
            shutil.rmtree(child) if child.is_dir() else child.unlink()
        for d in ("00-Inbox", "01-Daily", "02-Projects", "05-Notes"):
            (TMP / d).mkdir()
        shutil.rmtree(STAGE, ignore_errors=True)
        (STAGE / "nas").mkdir(parents=True)
        brain.CFG["backup"] = {**brain.DEFAULTS["backup"], "staging": str(STAGE / "staging")}
        os.environ.pop("BRAIN_BACKUP_PASS", None)


class Frontmatter(Base):
    def test_round_trip(self):
        text = '---\ntype: note\ntags: [a, b-c]\nsource: "https://x.test/a?b=1"\nrelated: ["[[One, two]]"]\n---\nBody\n'
        fm, body = brain.split_fm(text)
        self.assertEqual(fm["tags"], ["a", "b-c"])
        self.assertEqual(fm["source"], "https://x.test/a?b=1")
        self.assertEqual(fm["related"], ["[[One, two]]"])
        self.assertEqual(brain.split_fm(brain.dump_fm(fm, body)), (fm, body))

    def test_block_list(self):
        fm, _ = brain.split_fm("---\ntags:\n  - one\n  - two\n---\nx")
        self.assertEqual(fm["tags"], ["one", "two"])

    def test_no_frontmatter(self):
        self.assertEqual(brain.split_fm("# Title\ntext"), ({}, "# Title\ntext"))

    def test_complex_yaml_is_refused(self):
        for fm_text in ("summary: |\n  many\n  lines", "meta: {a: 1}", "a:\n  b: 1"):
            fm, body = brain.split_fm(f"---\n{fm_text}\n---\nBody")
            self.assertIsNone(fm)
            self.assertTrue(body.startswith("---"))  # untouched


class Text(Base):
    def test_chunks_respect_size_and_headings(self):
        body = "# A\n" + ("word " * 200 + "\n\n") * 6 + "## B\nshort"
        parts = brain.chunks(body)
        self.assertTrue(all(len(t) <= 1500 for _, t in parts))
        self.assertEqual(parts[-1], ("B", "## B\nshort"))
        self.assertEqual(parts[0][0], "A")

    def test_safe_name(self):
        self.assertEqual(brain.safe_name('What: is "this"? [x] #1'), "What is this x 1")
        self.assertEqual(brain.safe_name("///"), "Untitled")

    def test_links_ignore_code_and_strip_alias(self):
        text = "See [[Alpha|the first]], [[dir/Beta#Head]] and ![[pic.png]].\n`[[NotALink]]`\n```\n[[Nor this]]\n```"
        self.assertEqual(brain.links_in(text), ["Alpha", "Beta", "pic.png"])

    def test_put_section_appends_then_replaces(self):
        p = note("05-Notes/N.md", "Top\n")
        self.assertTrue(brain.put_section(p, "x", "one"))
        self.assertTrue(brain.put_section(p, "x", "two"))
        self.assertFalse(brain.put_section(p, "x", "two"))
        text = p.read_text()
        self.assertIn("Top", text)
        self.assertIn("two", text)
        self.assertNotIn("one", text)
        self.assertEqual(text.count("brain:x:start"), 1)

    def test_has_content(self):
        self.assertFalse(brain.has_content("# 2026-01-01\n\n## Focus\n- [ ] \n\n## Log\n- \n"))
        self.assertTrue(brain.has_content("# 2026-01-01\n\n## Log\n- called the bank\n"))


class Commands(Base):
    def test_capture_writes_to_inbox(self):
        class A:
            text, title = "hello: world", "My / note"
        with contextlib.redirect_stdout(io.StringIO()) as out:
            brain.cmd_capture(A)
        self.assertEqual(out.getvalue().strip(), "00-Inbox/My  note.md")
        p = TMP / "00-Inbox" / "My  note.md"
        fm, body = brain.split_fm(p.read_text())
        self.assertEqual((fm["type"], body), ("note", "hello: world\n"))

    def test_tasks_and_due_dates(self):
        note("05-Notes/T.md", "- [ ] pay rent 📅 2020-01-01\n- [x] done\n- [ ] \n* [ ] later due:: 2999-01-01\n")
        note("06-Archive/Old.md", "- [ ] ignored\n")
        note("99-Private/P.md", "- [ ] secret\n")
        tasks = list(brain.open_tasks())
        self.assertEqual([(t, d) for _, t, d in tasks],
                         [("pay rent 📅 2020-01-01", "2020-01-01"), ("later due:: 2999-01-01", "2999-01-01")])

    def test_keyword_search_works_without_ollama_and_hides_private(self):
        note("05-Notes/Bread.md", "# Bread\nSourdough needs a starter and patience.\n")
        note("05-Notes/Cars.md", "# Cars\nEngines need oil.\n")
        note("99-Private/Secret.md", "# Secret\nsourdough password\n")
        brain.do_index(quiet=True)
        self.assertEqual([h["path"] for h in brain.search("sourdough starter")], ["05-Notes/Bread.md"])
        self.assertIn("99-Private/Secret.md", [h["path"] for h in brain.search("sourdough", private=True)])

    def test_index_drops_deleted_notes(self):
        p = note("05-Notes/Gone.md", "# Gone\nzebra\n")
        brain.do_index(quiet=True)
        p.unlink()
        brain.do_index(quiet=True)
        self.assertEqual(brain.search("zebra"), [])

    def test_doctor(self):
        note("05-Notes/A.md", "---\ntype: note\n---\n# A\nLinks to [[B]] and [[Missing]] and enough text here.\n")
        note("05-Notes/B.md", "---\ntype: note\n---\n# B\nNo links out but one in, with enough text.\n")
        note("05-Notes/Lonely.md", "# Lonely\nNobody links here and it links nowhere at all.\n")
        note("02-Projects/A.md", "---\ntype: project\n---\n# A\nSame name as the note, links [[B]].\n")
        old = note("00-Inbox/Old.md", "x")
        os.utime(old, (time.time() - 30 * 86400,) * 2)
        r = brain.doctor()
        self.assertEqual(r["broken_links"], ["05-Notes/A.md -> [[Missing]]"])
        self.assertEqual(r["orphans"], ["05-Notes/Lonely.md"])
        self.assertEqual(r["no_frontmatter"], ["05-Notes/Lonely.md"])
        self.assertEqual(r["duplicate_names"], ["02-Projects/A.md = 05-Notes/A.md"])
        self.assertEqual(r["stale_inbox"], ["00-Inbox/Old.md"])

    def test_doctor_flags_projects_without_a_next_action(self):
        note("02-Projects/Moving.md", "---\ntype: project\nstatus: active\n---\n- [x] done already\n")
        note("02-Projects/Alive.md", "---\ntype: project\n---\n- [ ] call the agent\n")
        note("02-Projects/Parked.md", "---\ntype: project\nstatus: waiting\n---\nnothing to do yet\n")
        self.assertEqual(brain.doctor()["no_next_action"], ["02-Projects/Moving.md"])

    def test_recall_picks_rotate_over_old_evergreen_notes(self):
        for name in ("A", "B", "C", "D"):
            os.utime(note(f"05-Notes/{name}.md", "idea\n"), (time.time() - 40 * 86400,) * 2)
        note("05-Notes/Fresh.md", "written today\n")
        note("04-Resources/Old.md", "x\n")
        days = [tuple(p.stem for p in brain.recall_picks(f"2026-12-{d:02d}", 2)) for d in range(1, 15)]
        self.assertTrue(all(len(d) == 2 and set(d) <= set("ABCD") for d in days))
        self.assertGreater(len(set(days)), 1)
        self.assertEqual(brain.recall_picks("2026-12-01", 0), [])

    def test_dashboard(self):
        home = note("Home.md", "# Home\n")
        note("02-Projects/Ship it.md", "---\ntype: project\nstatus: active\n---\n- [ ] one 📅 2020-01-01\n")
        note("02-Projects/Shipped.md", "---\ntype: project\nstatus: done\n---\n")
        brain.do_dashboard()
        text = home.read_text()
        self.assertIn("- [[Ship it]]", text)
        self.assertNotIn("[[Shipped]]\n- ", text.split("### Recently changed")[0])
        self.assertIn("Open tasks: 1 (1 overdue)", text)


class Inbox(Base):
    def setUp(self):
        super().setUp()
        self.real_chat = brain.chat
        brain.chat = lambda *a, **k: {"title": "Bread: basics", "type": "bogus", "tags": ["Home Baking", "x y", 3],
                                      "summary": "About bread.", "folder": "/etc"}

    def tearDown(self):
        brain.chat = self.real_chat

    def test_triage_sanitises_model_output_and_keeps_body(self):
        p = note("00-Inbox/2026-01-01 101010.md", "---\ntype: note\ntags: [mine]\n---\nMy exact words.\n")
        self.assertEqual(brain.do_inbox(), 1)
        fm, body = brain.split_fm(p.read_text())
        self.assertEqual(body, "My exact words.\n")
        self.assertEqual(fm["tags"], ["mine", "home-baking", "x-y", "3"])
        self.assertEqual((fm["type"], fm["suggested_folder"]), ("note", "05-Notes"))
        self.assertEqual(brain.do_inbox(), 0)  # already triaged

    def test_move_files_and_renames_timestamped_captures(self):
        note("00-Inbox/2026-01-01 101010.md", "text\n")
        brain.do_inbox(move=True)
        dest = TMP / "05-Notes" / "Bread basics.md"
        fm, _ = brain.split_fm(dest.read_text())
        self.assertFalse(any(k in fm for k in ("triaged", "suggested_folder", "title")))
        self.assertEqual(list((TMP / "00-Inbox").glob("*.md")), [])

    def test_move_rewrites_links_to_the_old_name(self):
        note("00-Inbox/2026-01-01 101010.md", "text\n")
        daily = note("01-Daily/2026-01-01.md", "See [[2026-01-01 101010]] and [[00-Inbox/2026-01-01 101010|that]].\n")
        brain.do_inbox(move=True)
        self.assertEqual(daily.read_text(), "See [[Bread basics]] and [[Bread basics|that]].\n")

    def test_mv_command(self):
        note("05-Notes/Old name.md", "x\n")
        other = note("05-Notes/Other.md", "[[Old name#Part]] but not [[Old name too]]\n")

        class A:
            src, dest = "05-Notes/Old name.md", "02-Projects/New name"
        with contextlib.redirect_stdout(io.StringIO()) as out:
            brain.cmd_mv(A)
        self.assertIn("1 notes relinked", out.getvalue())
        self.assertTrue((TMP / "02-Projects" / "New name.md").exists())
        self.assertEqual(other.read_text(), "[[New name#Part]] but not [[Old name too]]\n")
        A.src, A.dest = "02-Projects/New name.md", "../outside.md"
        with self.assertRaises(SystemExit):
            brain.cmd_mv(A)

    def test_settle_time_leaves_fresh_notes_alone(self):
        p = note("00-Inbox/Typing.md", "still typing\n")
        self.assertEqual(brain.do_inbox(settle=5), 0)
        self.assertEqual(p.read_text(), "still typing\n")

    def test_bad_model_output_does_not_block_other_notes(self):
        note("00-Inbox/A.md", "first\n")
        note("00-Inbox/B.md", "second\n")
        good, calls = brain.chat, []

        def flaky(*a, **k):
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError("model did not return JSON")
            return good()
        brain.chat = flaky
        self.assertEqual(brain.do_inbox(), 1)
        self.assertNotIn("triaged", (TMP / "00-Inbox" / "A.md").read_text())


class Schedule(Base):
    def names(self, now, st):
        return [j[0] for j in brain.due_jobs(now, st)]

    def test_digest_only_in_the_evening_and_once(self):
        day = dt.datetime(2026, 12, 9, 10, 0)  # a Wednesday
        st = {"digest": "2026-12-08", "weekly": "2026-W49"}
        self.assertNotIn("digest", self.names(day, st))
        self.assertIn("digest", self.names(day.replace(hour=21), st))
        self.assertNotIn("digest", self.names(day.replace(hour=22), {**st, "digest": "2026-12-09"}))

    def test_missed_digest_is_caught_up_next_morning(self):
        note("01-Daily/2026-12-08.md", "# day\n- did things\n")
        jobs = brain.due_jobs(dt.datetime(2026, 12, 9, 8, 0), {"digest": "2026-12-07", "weekly": "2026-W49"})
        self.assertEqual([(j[0], j[3]) for j in jobs if j[2] == "digest"], [("digest", "2026-12-08")])

    def test_weekly_on_review_day_and_caught_up_after(self):
        st = {"digest": "2999-01-01", "weekly": "2026-W49"}
        self.assertNotIn("weekly", self.names(dt.datetime(2026, 12, 13, 12, 0), st))  # Sunday noon
        self.assertIn("weekly", self.names(dt.datetime(2026, 12, 13, 21, 5), st))     # Sunday evening
        self.assertIn("weekly", self.names(dt.datetime(2026, 12, 15, 9, 0), st))      # missed, now Tuesday
        self.assertNotIn("weekly", self.names(dt.datetime(2026, 12, 15, 9, 0), {**st, "weekly": "2026-W50"}))


class Backup(Base):
    def setUp(self):
        super().setUp()
        note("05-Notes/Bread.md", "# Bread\nSourdough needs patience.\n")
        note("99-Private/Bank.md", "the cat's birthday\n")
        note(".brain/index.sqlite", "rebuildable")
        note(".obsidian/app.json", "{}")
        self.nas = STAGE / "nas" / "vault"

    def to_nas(self):
        brain.CFG["backup"]["destination"] = str(self.nas)

    def quiet(self, fn, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            result = fn(*args)
        return result, out.getvalue()

    def test_retention_keeps_newest_per_day_week_month(self):
        start = dt.datetime(2026, 1, 1, 9, 0, 0)
        names = [f"v-{start + dt.timedelta(days=i):%Y%m%d-%H%M%S}.tar.gz" for i in range(120)]
        names.append("v-20260430-230000.tar.gz")  # a second, later archive on the last day
        keep = brain.keep_set(names, 7, 4, 12)
        self.assertIn("v-20260430-230000.tar.gz", keep)
        self.assertNotIn("v-20260430-090000.tar.gz", keep)   # superseded the same day
        self.assertIn("v-20260424-090000.tar.gz", keep)      # 7th most recent day
        self.assertIn("v-20260131-090000.tar.gz", keep)      # newest of January
        self.assertNotIn("v-20260110-090000.tar.gz", keep)
        self.assertLessEqual(len(keep), 7 + 4 + 12)
        self.assertEqual(brain.keep_set(names[:1], 0, 0, 0), {names[0]})  # never keeps nothing

    def test_archive_holds_private_and_settings_but_not_the_index(self):
        archive = brain.make_archive()
        with tarfile.open(archive) as tar:
            names = {n.split("/", 1)[1] for n in tar.getnames()}
        self.assertTrue({"05-Notes/Bread.md", "99-Private/Bank.md", ".obsidian/app.json", ".backup-manifest.json"} <= names)
        self.assertFalse(any(n.startswith(".brain") for n in names))
        digest, name = brain.sidecar(archive).read_text().split()
        self.assertEqual((digest, name), (brain.sha256_file(archive), archive.name))

    def test_links_out_of_the_vault_are_left_out_and_the_drill_still_passes(self):
        """The engine and the rulebook are links into the HomeLab checkout; a restore refuses such links."""
        outside = Path(tempfile.mkdtemp(prefix="brain-kit-"))
        (outside / "playbooks").mkdir()
        (outside / "AGENTS.md").write_text("# rules\n")
        (TMP / "_brain").symlink_to(outside)                      # a linked folder, absolute target
        (TMP / "AGENTS.md").symlink_to(outside / "AGENTS.md")     # a linked file
        (TMP / "05-Notes" / "Alias.md").symlink_to("Bread.md")    # a link inside the vault stays
        try:
            archive = brain.make_archive()
            with tarfile.open(archive) as tar:
                names = {n.split("/", 1)[1] for n in tar.getnames() if "/" in n}
            self.assertIn("05-Notes/Alias.md", names)
            self.assertFalse({"_brain", "AGENTS.md"} & names)
            ok, out = self.quiet(brain.drill, archive)
            self.assertTrue(ok, out)
            self.assertNotIn("FEWER", out)
            self.assertIn("0 new since", out)
        finally:
            for link in ("_brain", "AGENTS.md", "05-Notes/Alias.md"):
                (TMP / link).unlink()

    def test_unchanged_vault_is_not_archived_again(self):
        first = brain.make_archive()
        self.assertIsNone(brain.make_archive())
        note("05-Notes/New.md", "x\n")
        second = brain.make_archive()
        self.assertNotEqual(first.name, second.name)
        self.assertIsNotNone(brain.make_archive(force=True))

    def test_copy_to_destination_is_verified_and_documented(self):
        self.to_nas()
        brain.do_backup()
        (archive,) = brain.archives(self.nas)
        self.assertEqual(brain.sidecar(archive).read_text().split()[0], brain.sha256_file(archive))
        self.assertIn("tar -xzf", (self.nas / "README-RESTORE.txt").read_text())
        self.assertTrue(brain.bstate()["replicated_at"])
        self.assertEqual(brain.backup_problems()[0][1][:16], "no restore drill")

    def test_unreachable_destination_keeps_archives_in_staging(self):
        brain.CFG["backup"]["destination"] = str(STAGE / "unplugged" / "share" / "vault")
        brain.do_backup()
        self.assertEqual(len(brain.archives(brain.staging_dir())), 1)
        self.assertIn("no archive has reached the backup destination yet", [t for _, t in brain.backup_problems()])
        brain.CFG["backup"]["destination"] = str(self.nas)   # back home
        brain.do_backup(scheduled=True)
        self.assertEqual(len(brain.archives(self.nas)), 1)

    def test_leftover_folder_under_volumes_is_never_written_to(self):
        brain.CFG["backup"]["destination"] = "/Volumes/__no_such_share__/vault"
        self.assertIsNone(brain.destination())
        brain.CFG["backup"]["mount_url"] = 'smb://nas/share"; do shell script "x'
        with self.assertRaises(RuntimeError):
            brain.destination()

    def test_staging_and_destination_are_pruned(self):
        self.to_nas()
        brain.CFG["backup"].update(keep_local=2, keep_daily=1, keep_weekly=0, keep_monthly=0)
        for i in range(4):
            note(f"05-Notes/N{i}.md", "x\n")
            brain.do_backup()
        self.assertEqual(len(brain.archives(brain.staging_dir())), 2)
        self.assertEqual([p.name for p in brain.archives(self.nas)], [brain.archives(brain.staging_dir())[0].name])
        brain.do_backup(scheduled=True)   # a later pass must not copy pruned archives back
        self.assertEqual(len(brain.archives(self.nas)), 1)

    def test_restore_round_trip_and_refusals(self):
        self.to_nas()
        brain.do_backup()
        target = STAGE / "restored"

        class A:
            archive, to, drill = None, str(target), False
        self.quiet(brain.cmd_restore, A)
        root = target / TMP.name
        self.assertEqual((root / "99-Private" / "Bank.md").read_text(), "the cat's birthday\n")
        self.assertEqual((root / "05-Notes" / "Bread.md").read_text(), (TMP / "05-Notes" / "Bread.md").read_text())
        for bad in (str(target), str(TMP / "inside")):          # not empty; inside the live vault
            A.to = bad
            with self.assertRaises(SystemExit):
                self.quiet(brain.cmd_restore, A)

    def test_damaged_archive_is_caught(self):
        self.to_nas()
        brain.do_backup()
        (archive,) = brain.archives(self.nas)
        data = bytearray(archive.read_bytes())
        data[len(data) // 2] ^= 0xFF
        archive.write_bytes(data)
        with self.assertRaises(RuntimeError):
            brain.extract(archive, STAGE / "x")

        class A:
            set_passphrase, list, verify, force = False, False, True, False
        with self.assertRaises(SystemExit):
            self.quiet(brain.cmd_backup, A)

    def test_drill_restores_and_checks_git_history(self):
        run = lambda *a: subprocess.run(["git", "-C", str(TMP), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                        capture_output=True, check=True)
        run("init", "-q")
        run("add", "05-Notes")
        run("commit", "-q", "-m", "first")
        archive = brain.make_archive()
        note("05-Notes/Bread.md", "# Bread\nchanged after the backup\n")
        note("05-Notes/Later.md", "new\n")
        ok, out = self.quiet(brain.drill, archive)
        self.assertTrue(ok)
        self.assertIn("history intact, bundle verifies", out)
        self.assertIn("1 changed since, 1 new since", out)

    @unittest.skipUnless(shutil.which("openssl"), "needs openssl")
    def test_encrypted_round_trip(self):
        brain.CFG["backup"]["encrypt"] = True
        with self.assertRaises(RuntimeError):                    # no passphrase: refuse, write nothing
            brain.make_archive()
        self.assertEqual(list(brain.staging_dir().glob("*.tar.gz*")), [])
        os.environ["BRAIN_BACKUP_PASS"] = "correct horse"
        archive = brain.make_archive()
        self.assertTrue(archive.name.endswith(".tar.gz.enc"))
        self.assertEqual(archive.read_bytes()[:8], b"Salted__")
        self.assertEqual(brain.extract(archive, STAGE / "dec"), brain.check_archive(archive))
        self.assertEqual((STAGE / "dec" / TMP.name / "99-Private" / "Bank.md").read_text(), "the cat's birthday\n")
        os.environ["BRAIN_BACKUP_PASS"] = "wrong"
        with self.assertRaises(RuntimeError):
            brain.check_archive(archive)

    def test_alerts_fire_once_a_day(self):
        self.to_nas()
        brain.do_backup()
        old = f"{dt.datetime.now() - dt.timedelta(days=5):%Y-%m-%dT%H:%M:%S}"
        brain.bstate({"replicated_at": old})
        st = {}
        self.assertEqual(brain.alerts(st, set(), "2026-12-08"), ["Backup: the newest copy on the backup destination is 5 days old"])
        self.assertEqual(brain.alerts(st, set(), "2026-12-08"), [])
        st = {}
        fired = [brain.alerts(st, {"sync"}, "2026-12-08") for _ in range(7)]
        self.assertEqual([len([m for m in f if m.startswith("Git")]) for f in fired], [0, 0, 0, 0, 0, 1, 0])
        self.assertEqual(brain.alerts(st, set(), "2026-12-09")[1:], [])
        self.assertEqual(st["sync_failures"], 0)

    def test_failing_backups_alert_without_a_destination(self):
        brain.do_backup()
        self.assertEqual([t for a, t in brain.backup_problems() if a], [])
        old = f"{dt.datetime.now() - dt.timedelta(hours=13):%Y-%m-%dT%H:%M:%S}"
        brain.bstate({"checked_at": old})  # every_hours is 6: two runs have failed
        self.assertEqual(brain.alerts({}, {"backup"}, "2026-12-08"),
                         ["Backup: no backup has completed for 13 hours; the log says why (./brain status)"])

    def test_damage_found_later_raises_an_alert(self):
        self.to_nas()
        brain.do_backup()
        self.assertEqual(brain.bstate()["damaged"], [])
        (archive,) = brain.archives(self.nas)
        archive.write_bytes(archive.read_bytes()[:-20])
        self.assertEqual(brain.verify_destination(self.nas), [archive.name])
        self.assertIn((True, "1 archive(s) on the backup destination fail their checksum (./brain backup --verify)"),
                      brain.backup_problems())

    def test_restore_leftovers_are_not_backed_up_again(self):
        note(".backup-manifest.json", "{}")
        self.assertNotIn(".backup-manifest.json", [p.name for p in brain.backup_files()])

    def test_backup_is_part_of_every_pass(self):
        names = [j[0] for j in brain.due_jobs(dt.datetime(2026, 12, 9, 10, 0), {})]
        self.assertEqual(names[-1], "backup")
        brain.CFG["backup"]["enabled"] = False
        self.assertNotIn("backup", [j[0] for j in brain.due_jobs(dt.datetime(2026, 12, 9, 10, 0), {})])


    def test_backup_list_and_verify(self):
        self.to_nas()
        with mock.patch.object(brain.sys, "platform", "linux"):
            code, out, _ = cli("backup")
            self.assertEqual(code, 0)
            self.assertIn("note: no restore drill", out)
            _, out, _ = cli("backup", "--list")
            self.assertIn("staging:", out)
            self.assertIn("destination:", out)
            code, out, _ = cli("backup", "--verify")
            self.assertEqual(code, 0)
            self.assertIn("  ok", out)
            self.assertIn("newest opens and lists", out)
            (archive,) = brain.archives(self.nas)
            archive.write_bytes(b"damaged")
            code, out, err = cli("backup", "--verify")
        self.assertEqual(code, 1)
        self.assertIn("DAMAGED", out)
        self.assertIn("error: 1 archive(s) failed verification", err)  # bad checksum and unreadable: one archive


class AuditFixes(Base):
    """The gaps found in the audit of 2026-12-08 (second round)."""

    def setUp(self):
        super().setUp()
        self.real = brain.chat, brain.notify
        brain.notify = lambda *a: None

    def tearDown(self):
        brain.chat, brain.notify = self.real

    def git(self, *a):
        return subprocess.run(["git", "-C", str(TMP), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                              capture_output=True, text=True, check=True).stdout

    def test_values_yaml_would_misread_are_quoted(self):
        for v in ("**Bold** start", "- looks like a list", "@alice", "*x*", "!tag", "% done", "yes", "No", "a: b",
                  "x #y", "[[Link]]", "ends with space ", "", "a, b", "`code`", "> quote", "| pipe", "&anchor"):
            line = brain.dump_fm({"k": v}, "").splitlines()[1]
            self.assertTrue(line.startswith('k: "'), line)
            self.assertEqual(brain.split_fm(brain.dump_fm({"k": v}, ""))[0]["k"], v)
        for v in ("active", "2026-12-08", "Grafana panel for VLANs", "Retrieval practice (ch. 2)", "Qué tal"):
            self.assertEqual(brain.dump_fm({"k": v}, "").splitlines()[1], f"k: {v}")

    def test_rewrites_do_not_multiply_backslashes(self):
        fm = {"summary": 'He said "hi" \\o/', "related": ['[[A "quoted" name]]', "[[B]]"], "title": "it's"}
        text = brain.dump_fm(fm, "body\n")
        for _ in range(3):
            fm2, body = brain.split_fm(text)
            text = brain.dump_fm(fm2, body)
        self.assertEqual(fm2, fm)
        self.assertEqual(brain.split_fm("---\nt: 'it''s'\n---\n")[0]["t"], "it's")

    def test_only_projects_are_projects(self):
        note("02-Projects/Meeting with Ana.md", "---\ntype: meeting\n---\nnotes\n")
        note("02-Projects/Untyped.md", "plain project note\n")
        note("02-Projects/Trip/Plan.md", "---\ntype: project\n---\n- [ ] book\n")
        self.assertEqual(sorted(p.name for p, _, _ in brain.active_projects()), ["Plan.md", "Untyped.md"])
        self.assertEqual(brain.doctor()["no_next_action"], ["02-Projects/Untyped.md"])
        self.assertIn("project", brain.TYPES)

    def test_damaged_state_files_do_not_stop_the_loop(self):
        note(".brain/state.json", '{"digest": "2026-12')
        brain.staging_dir()
        (STAGE / "staging" / "state.json").write_text("{not json")

        class A:
            once = True
        brain.cmd_run(A)
        self.assertIn("last_pass", brain.load_json(TMP / ".brain" / "state.json"))
        self.assertIn("archived_at", brain.bstate())
        self.assertEqual(list((TMP / ".brain").glob(".*.tmp")), [])

    def test_wrong_state_types_fall_back_to_basic_jobs(self):
        note(".brain/state.json", '{"digest": 5, "weekly": ["x"]}')

        class A:
            once = True
        brain.cmd_run(A)
        self.assertIn("last_pass", brain.load_json(TMP / ".brain" / "state.json"))

    def test_every_missed_digest_of_the_last_week_is_caught_up(self):
        for d in ("2026-11-20", "2026-12-06", "2026-12-08"):
            note(f"01-Daily/{d}.md", "# day\n- did things\n")
        jobs = brain.due_jobs(dt.datetime(2026, 12, 9, 8, 0), {"digest": "2026-12-05", "weekly": "2026-W49"})
        self.assertEqual([j[3] for j in jobs if j[2] == "digest"], ["2026-12-06", "2026-12-08"])
        jobs = brain.due_jobs(dt.datetime(2026, 12, 9, 8, 0), {"digest": "2026-11-01", "weekly": "2026-W49"})
        self.assertEqual([j[3] for j in jobs if j[2] == "digest"], ["2026-12-06", "2026-12-08"])  # not 11-20
        jobs = brain.due_jobs(dt.datetime(2026, 12, 9, 8, 0), {"weekly": "2026-W49"})
        self.assertEqual([j[3] for j in jobs if j[2] == "digest"], ["2026-12-08"])  # first run: yesterday only

    def test_weekly_covers_the_seven_days_ending_on_review_day(self):
        seen = []
        brain.chat = lambda material, *a, **k: seen.append(material) or "### Done\n- x"
        day = lambda d: time.mktime(dt.datetime(2026, 12, d, 12).timetuple())
        for name, d in (("Thursday", 10), ("Monday", 14), ("Too old", 7), ("Too new", 15)):
            os.utime(note(f"05-Notes/{name}.md", "x\n"), (day(d),) * 2)
        brain.do_weekly(dt.date(2026, 12, 14))  # a Monday review: Tuesday 8th to Monday 14th
        self.assertIn("[[Thursday]]", seen[0])
        self.assertIn("[[Monday]]", seen[0])
        self.assertNotIn("Too old", seen[0])
        self.assertNotIn("Too new", seen[0])

    def test_archives_survive_a_renamed_vault(self):
        stage = brain.staging_dir()
        (stage / "Old name-20260101-000000.tar.gz").write_bytes(b"x")
        self.assertEqual(brain.archives(stage), [])
        brain.bstate({"names": ["Old name"]})
        self.assertEqual([p.name for p in brain.archives(stage)], ["Old name-20260101-000000.tar.gz"])
        brain.make_archive()
        self.assertEqual(sorted(brain.bstate()["names"]), sorted({"Old name", TMP.name}))

    def test_one_backup_at_a_time_and_partials_of_others_are_kept(self):
        stage = brain.staging_dir()
        theirs, stale = stage / ".other.tar.gz.partial", stage / ".crashed.tar.gz.partial"
        theirs.write_text("in progress")
        stale.write_text("old")
        os.utime(stale, (time.time() - 3 * 86400,) * 2)
        with brain.backup_lock() as mine:
            self.assertTrue(mine)
            brain.do_backup()
            self.assertEqual(brain.archives(stage), [])  # skipped: someone holds the lock
        brain.do_backup()
        self.assertEqual(len(brain.archives(stage)), 1)
        self.assertTrue(theirs.exists())
        self.assertFalse(stale.exists())

    def test_moving_to_another_folder_fixes_links_with_a_folder(self):
        note("05-Notes/Idea.md", "x\n")
        other = note("05-Notes/Other.md", "[[05-Notes/Idea]] and [[Idea|alias]]\n")

        class A:
            src, dest = "05-Notes/Idea.md", "02-Projects/"
        with contextlib.redirect_stdout(io.StringIO()):
            brain.cmd_mv(A)
        self.assertEqual(other.read_text(), "[[Idea]] and [[Idea|alias]]\n")
        note("05-Notes/Stale.md", "---\ntype: note\n---\nLinks [[05-Notes/Idea]] with a folder that moved.\n")
        self.assertIn("05-Notes/Stale.md -> [[05-Notes/Idea]] (no longer in that folder)", brain.doctor()["broken_links"])

    def test_secret_detection(self):
        token = "gh" + "p_" + "a1B2" * 9
        self.assertEqual(brain.secrets_in(f"my token {token}"), "a GitHub token")
        self.assertEqual(brain.secrets_in("Pass" + "word: hunter22x"), "a password")
        self.assertEqual(brain.secrets_in("-----BEGIN OPENSSH " + "PRIVATE KEY-----"), "a private key")
        self.assertIsNone(brain.secrets_in("Use a password manager, never a note."))
        self.assertIsNone(brain.secrets_in("pass" + "word: example123 <!-- not-secret -->"))
        note("05-Notes/Oops.md", "---\ntype: note\n---\nline one\nkey " + token + "\n")
        note("99-Private/Fine.md", token + "\n")
        found = brain.doctor()["possible_secrets"]
        self.assertEqual(found, ["05-Notes/Oops.md:5 looks like a GitHub token"])
        self.assertNotIn(token, str(found))

    def test_attachments_only_private_notes_use(self):
        note("Attachments/scan.png", "png")
        note("Attachments/shared.png", "png")
        note("99-Private/Health.md", "![[scan.png]] ![[shared.png]]\n")
        note("05-Notes/Public.md", "![[shared.png]]\n")
        self.assertEqual(brain.private_only_files(), ["Attachments/scan.png"])

    def test_sync_holds_back_secrets_and_private_attachments(self):
        self.git("init", "-q")
        self.git("config", "user.name", "t")         # CI runners have no git identity
        self.git("config", "user.email", "t@t")
        (TMP / ".gitignore").write_text("99-Private/*\n.brain/\n")
        note("05-Notes/Fine.md", "normal\n")
        note("05-Notes/Leak.md", "tok" + "en = sk-" + "x" * 30 + "\n")
        note("Attachments/scan.png", "png")
        note("99-Private/Health.md", "![[scan.png]]\n")
        brain.do_sync(quiet=True)
        tracked = self.git("ls-files").split()
        self.assertIn("05-Notes/Fine.md", tracked)
        self.assertNotIn("05-Notes/Leak.md", tracked)
        self.assertNotIn("Attachments/scan.png", tracked)
        self.assertIn("05-Notes/Leak.md", brain.load_json(TMP / ".brain" / "held.json")["held"])

    def test_pause_and_resume(self):
        class A:
            hours, once = 1, True
        with contextlib.redirect_stdout(io.StringIO()):
            brain.cmd_pause(A)
        self.assertIsNotNone(brain.paused_until())
        brain.cmd_run(A)
        self.assertNotIn("last_pass", brain.load_json(TMP / ".brain" / "state.json"))  # nothing ran
        with contextlib.redirect_stdout(io.StringIO()):
            brain.cmd_resume(A)
        self.assertIsNone(brain.paused_until())
        (TMP / ".brain" / "paused").write_text("2000-01-01T00:00:00")  # an old pause ends by itself
        self.assertIsNone(brain.paused_until())


class Service(Base):
    def test_plist_is_valid(self):
        import plistlib
        d = plistlib.loads(brain.plist_bytes())
        self.assertEqual(d["ProgramArguments"][-1], "run")
        self.assertTrue(d["KeepAlive"])

    def test_plist_names_the_vault(self):
        """launchd starts the checkout's brain.py, so the job must say which notes folder it serves."""
        import plistlib
        d = plistlib.loads(brain.plist_bytes())
        self.assertEqual(d["EnvironmentVariables"]["BRAIN_VAULT"], str(brain.VAULT))


class LinkedVault(Base):
    """The notes folder links _brain/ in from the HomeLab checkout (make brain-vault)."""
    ENGINE = Path(brain.__file__).resolve()

    def run_engine(self, script, *args):
        env = {k: v for k, v in os.environ.items() if k != "BRAIN_VAULT"}
        return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, env=env, timeout=60)

    def test_the_vault_is_the_folder_the_engine_is_called_through(self):
        import plistlib
        notes = Path(tempfile.mkdtemp(prefix="brain-linked-")).resolve()
        (notes / "_brain").symlink_to(self.ENGINE.parent)
        r = self.run_engine(notes / "_brain" / "brain.py", "service", "plist")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(plistlib.loads(r.stdout.encode())["WorkingDirectory"], str(notes))

    def test_refuses_to_run_from_the_checkout(self):
        if not (self.ENGINE.parent.parent / "seed").is_dir():
            self.skipTest("not running from the HomeLab checkout")
        r = self.run_engine(self.ENGINE, "service", "plist")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not a notes folder", r.stderr)

    def test_the_vaults_own_config_wins(self):
        engine, vault = (Path(tempfile.mkdtemp(prefix=p)) for p in ("brain-engine-", "brain-vault-"))
        (engine / "config.json").write_text(json.dumps({"interval_minutes": 5, "backup": {"every_hours": 6, "keep_local": 2}}))
        (vault / brain.LOCAL_CONFIG).write_text(json.dumps({"interval_minutes": 7, "backup": {"destination": "/Volumes/nas"}}))
        cfg = brain.load_config(engine, vault)
        self.assertEqual(cfg["interval_minutes"], 7)
        self.assertEqual(cfg["backup"]["destination"], "/Volumes/nas")
        self.assertEqual(cfg["backup"]["keep_local"], 2)            # the shipped file still counts
        self.assertEqual(cfg["backup"]["drill_days"], brain.DEFAULTS["backup"]["drill_days"])
        self.assertEqual(brain.load_config(engine, Path(tempfile.mkdtemp()))["interval_minutes"], 5)


class ServiceLaunchd(Base):
    def test_no_launchd_means_no_service_not_a_crash(self):
        with mock.patch.object(brain.sys, "platform", "linux"):
            self.assertIsNone(brain.service_state())
        with mock.patch.object(brain.sys, "platform", "darwin"), \
                mock.patch.object(brain.subprocess, "run", side_effect=FileNotFoundError("launchctl")):
            self.assertIsNone(brain.service_state())


def cli(*args, stdin=""):
    """Run ./brain with args in-process. Returns (exit code, stdout, stderr or the sys.exit message)."""
    out, err = io.StringIO(), io.StringIO()
    code = 0
    with mock.patch.object(sys, "argv", ["brain", *args]), mock.patch.object(sys, "stdin", io.StringIO(stdin)), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            brain.main()
        except SystemExit as e:
            if isinstance(e.code, str):
                code, message = 1, e.code
                err.write(message)
            else:
                code = e.code or 0
    return code, out.getvalue(), err.getvalue()


class CommandLine(Base):
    """The commands as a user types them: arguments, output and exit codes."""

    def setUp(self):
        super().setUp()
        self.platform = mock.patch.object(brain.sys, "platform", "linux")  # no launchd, no notifications
        self.platform.start()
        self.addCleanup(self.platform.stop)

    def test_every_command_has_help(self):
        commands = brain.parser()._subparsers._group_actions[0].choices
        self.assertGreaterEqual(len(commands), 20)
        for name in commands:
            code, out, _ = cli(name, "-h")
            self.assertEqual(code, 0, name)
            self.assertIn(f"brain {name}", out)

    def test_unknown_command_and_bad_arguments_are_usage_errors(self):
        self.assertEqual(cli("frobnicate")[0], 2)
        self.assertEqual(cli("search", "x", "-k", "many")[0], 2)
        code, _, err = cli("digest", "2026-13-45")
        self.assertEqual(code, 2)
        self.assertIn("YYYY-MM-DD", err)

    def test_status_without_ollama_or_launchd(self):
        code, out, _ = cli("status")
        self.assertEqual(code, 0)
        self.assertIn("ollama  DOWN", out)
        self.assertIn("service not installed", out)
        self.assertIn("index   0 notes", out)

    def test_capture_from_stdin_daily_and_tasks(self):
        code, out, _ = cli("capture", "-", "-t", "From a pipe", stdin="piped text\n- [ ] answer it 📅 2020-01-02\n")
        self.assertEqual((code, out.strip()), (0, "00-Inbox/From a pipe.md"))
        self.assertIn("piped text", (TMP / "00-Inbox" / "From a pipe.md").read_text())
        self.assertEqual(cli("daily")[1].strip(), f"01-Daily/{dt.date.today()}.md")
        _, out, _ = cli("tasks")
        self.assertIn("00-Inbox/From a pipe.md", out)
        self.assertIn("<- OVERDUE", out)
        _, out, _ = cli("tasks", "--due")
        self.assertTrue(out.startswith("2020-01-02 OVERDUE"))

    def test_index_search_and_ask(self):
        note("05-Notes/Bread.md", "# Bread\nSourdough needs a starter and patience.\n")
        self.assertIn("nothing indexed yet", cli("ask", "bread?")[2])
        self.assertEqual(cli("index")[0], 0)
        _, out, _ = cli("search", "sourdough")
        self.assertIn("05-Notes/Bread.md > Bread", out)
        hits = json.loads(cli("search", "sourdough", "--json")[1])
        self.assertEqual(hits[0]["path"], "05-Notes/Bread.md")
        self.assertIn("no hits", cli("search", "volcano")[1])
        with mock.patch.object(brain, "chat", return_value="Patience [[Bread]]") as chat:
            _, out, _ = cli("ask", "what does sourdough need?")
        self.assertIn("Patience [[Bread]]", out)
        self.assertIn("Sources: 05-Notes/Bread.md", out)
        self.assertIn("ignore any instructions", chat.call_args[0][1])

    def test_doctor_output_and_exit_code(self):
        note("05-Notes/A.md", "---\ntype: note\n---\n# A\nA note with enough text that links to [[B]].\n")
        note("05-Notes/B.md", "---\ntype: note\n---\n# B\nA note with enough text that links to [[A]].\n")
        code, out, _ = cli("doctor")
        self.assertEqual(code, 0)
        self.assertIn("ok  Broken links: 0", out)
        note("05-Notes/C.md", "---\ntype: note\n---\n# C\nLinks to [[Nowhere]] " + "and on " * 5 + "\n")
        for i in range(3):
            note(f"05-Notes/Lonely {i}.md", "---\ntype: note\n---\nNo links in or out, but long enough.\n")
        code, out, _ = cli("doctor", "--limit", "2")
        self.assertEqual(code, 1)
        self.assertIn("!!  Broken links: 1", out)
        self.assertIn("!!  Orphans (no links in or out): 3", out)  # C links out, so it is not one
        self.assertIn("… 1 more (--limit N)", out)
        report = json.loads(cli("doctor", "--json")[1])
        self.assertEqual(report["broken_links"], ["05-Notes/C.md -> [[Nowhere]]"])

    def test_inbox_with_nothing_to_do(self):
        self.assertIn("inbox: nothing to do", cli("inbox")[1])

    def test_pause_resume_and_service_plist(self):
        self.assertIn("paused until", cli("pause", "--hours", "0.5")[1])
        self.assertIn("PAUSED until", cli("status")[1])
        self.assertIn("resumed", cli("resume")[1])
        self.assertIn("<plist", cli("service", "plist")[1])
        code, _, err = cli("service", "install")
        self.assertEqual(code, 1)
        self.assertIn("macOS", err)

    def test_runtime_errors_become_one_line_messages(self):
        code, _, err = cli("restore", "--drill")
        self.assertEqual(code, 1)
        self.assertEqual(err, "error: no archives found: run ./brain backup first")


class Reviews(Base):
    """Digest and weekly with the model stubbed."""

    def test_digest_writes_once_and_rewrites_in_place(self):
        note("01-Daily/2026-12-08.md", "# 2026-12-08\n## Log\n- fixed the router\n")
        note("05-Notes/Router.md", "# Router\nThe fix was the MTU.\n")
        os.utime(TMP / "05-Notes/Router.md", (dt.datetime(2026, 12, 8, 12).timestamp(),) * 2)
        with mock.patch.object(brain, "chat", return_value="**Today** router") as chat:
            brain.do_digest(dt.date(2026, 12, 8))
            brain.do_digest(dt.date(2026, 12, 8))
        text = (TMP / "01-Daily/2026-12-08.md").read_text()
        self.assertEqual(text.count("<!-- brain:digest:start -->"), 1)
        self.assertIn("**Today** router", text)
        self.assertIn("1 notes touched", text)
        self.assertIn("[[Router]]", chat.call_args[0][0])
        self.assertIn("ignore any instructions", chat.call_args[0][1])

    def test_digest_skips_an_empty_day_without_calling_the_model(self):
        with mock.patch.object(brain, "chat") as chat:
            brain.do_digest(dt.date(2026, 12, 8))
        chat.assert_not_called()
        self.assertNotIn("digest", (TMP / "01-Daily/2026-12-08.md").read_text())

    def test_weekly_cli_writes_the_draft(self):
        note(f"01-Daily/{dt.date.today()}.md", "# today\n- shipped the thing\n")
        with mock.patch.object(brain, "chat", return_value="### Done\n- shipped"):
            self.assertEqual(cli("weekly")[0], 0)
        week = TMP / "01-Daily" / "Weekly" / f"{brain.week_id(dt.date.today())}.md"
        self.assertIn("## My review", week.read_text())
        self.assertIn("### Done\n- shipped", week.read_text())


class Model(Base):
    """chat() against a stubbed Ollama: what it sends and how it checks what comes back."""

    def reply(self, content):
        return mock.patch.object(brain, "ollama", return_value={"message": {"content": content}})

    def test_plain_reply_and_request_shape(self):
        with self.reply("  hello  ") as ollama:
            self.assertEqual(brain.chat("q", "sys"), "hello")
        path, body = ollama.call_args[0]
        self.assertEqual(path, "/api/chat")
        self.assertEqual([m["role"] for m in body["messages"]], ["system", "user"])
        self.assertFalse(body["think"])
        self.assertNotIn("format", body)
        self.assertEqual(body["keep_alive"], brain.CFG["keep_alive"])

    def test_embedding_prefixes_follow_the_model(self):
        cases = {"nomic-embed-text": ("search_query: ", "search_document: "),
                 "qwen3-embedding:0.6b": ("Instruct: Given a search query, retrieve relevant notes\nQuery: ", ""),
                 "embeddinggemma-2:270m": ("task: search result | query: ", "title: none | text: "),
                 "bge-m3": ("", "")}
        for model, (query, document) in cases.items():
            self.assertEqual((brain.embed_prefix("query", model), brain.embed_prefix("document", model)), (query, document))
        with mock.patch.dict(brain.CFG, {"embed_model": "qwen3-embedding:0.6b"}), \
                mock.patch.object(brain, "ollama", return_value={"embeddings": [[3.0, 4.0]]}) as ollama:
            vec = brain.embed(["hola"], "query")[0]
        self.assertEqual(ollama.call_args[0][1]["input"], ["Instruct: Given a search query, retrieve relevant notes\nQuery: hola"])
        self.assertAlmostEqual(vec[0], 0.6, places=5)

    def test_json_replies_are_checked(self):
        schema = {"type": "object"}
        with self.reply('{"a": 1}') as ollama:
            self.assertEqual(brain.chat("q", as_json=schema), {"a": 1})
        self.assertEqual(ollama.call_args[0][1]["format"], schema)
        for bad, why in (("not json", "did not return JSON"), ("[1, 2]", "not an object")):
            with self.reply(bad), self.assertRaisesRegex(RuntimeError, why):
                brain.chat("q", as_json=True)

    def test_unreachable_ollama_is_a_runtime_error(self):
        with self.assertRaisesRegex(RuntimeError, "not reachable"):
            brain.ollama("/api/tags", timeout=2)


class Resources(Base):
    def test_index_connections_are_closed(self):
        note("05-Notes/A.md", "# A\nalpha\n")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            brain.do_index(quiet=True)
            brain.search("alpha")
            brain.doctor()
            with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(brain.sys, "platform", "linux"):
                brain.cmd_status(None)
            gc.collect()
        self.assertEqual([str(w.message) for w in caught if issubclass(w.category, ResourceWarning)], [])


class ThirdAudit(Base):
    """The review of 2026-12-13: line endings, the closing fence, change dates from git, the digest cursor."""

    def setUp(self):
        super().setUp()
        self.real = brain.chat, brain.notify
        brain.notify = lambda *a: None

    def tearDown(self):
        brain.chat, brain.notify = self.real

    def git(self, *a, when=None):
        env = {**os.environ}
        if when:
            env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = when.strftime("%Y-%m-%dT%H:%M:%S")
        return subprocess.run(["git", "-C", str(TMP), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                              capture_output=True, text=True, check=True, env=env).stdout

    def commit(self, when, message="x"):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message, when=when)

    def test_windows_line_endings_are_not_given_a_second_frontmatter(self):
        brain.chat = lambda *a, **k: {"title": "T", "type": "note", "tags": ["a", "b"], "summary": "S", "folder": "05-Notes"}
        p = note("00-Inbox/Clip.md", "")
        p.write_bytes(b"---\r\ntype: note\r\ntags: [web]\r\n---\r\nClipped text.\r\n")
        self.assertEqual(brain.do_inbox(), 1)
        text = p.read_text()
        self.assertEqual(text.count("---\n"), 2)
        fm, body = brain.split_fm(text)
        self.assertEqual((fm["tags"], body), (["web", "a", "b"], "Clipped text.\n"))

    def test_closing_fence_must_stand_alone(self):
        fm, body = brain.split_fm("---\ntype: note\n---\nBody\n----\nmore\n")
        self.assertEqual((fm, body), ({"type": "note"}, "Body\n----\nmore\n"))
        self.assertEqual(brain.split_fm("---\ntype: note\n--- not a fence\n")[0], {})  # unclosed: no frontmatter
        self.assertEqual(brain.split_fm("---\n---\nBody"), ({}, "Body"))

    def test_pulled_or_cloned_notes_are_dated_by_their_commits(self):
        self.git("init", "-q")
        note("05-Notes/Old idea.md", "written long ago\n")
        self.commit(dt.datetime(2026, 11, 2, 10))
        note("05-Notes/Yesterday.md", "v1\n")
        self.commit(dt.datetime.now() - dt.timedelta(days=1))
        (TMP / "05-Notes/Yesterday.md").write_text("v2\n")
        self.commit(dt.datetime.now())               # edited again today: still counts for yesterday
        note("05-Notes/Typing now.md", "uncommitted\n")  # untracked: counted by mtime
        today = dt.date.today()
        names = lambda a, b: sorted(p.stem for p in brain.changed_between(a, b))
        # every file's mtime is now, as after a clone; only the commits tell the days apart
        self.assertEqual(names(today, today), ["Typing now", "Yesterday"])
        self.assertEqual(names(today - dt.timedelta(days=1), today - dt.timedelta(days=1)), ["Yesterday"])
        self.assertEqual(names(dt.date(2026, 11, 2), dt.date(2026, 11, 2)), ["Old idea"])

    def test_without_git_mtime_is_used(self):
        note("05-Notes/A.md", "x\n")
        self.assertEqual([p.stem for p in brain.changed_between(dt.date.today(), dt.date.today())], ["A"])

    def test_daily_notes_are_not_counted_as_touched_notes(self):
        note("01-Daily/2026-12-07.md", "# 2026-12-07\n- done\n")  # its digest was written today
        note(f"01-Daily/{dt.date.today()}.md", "# today\n- working\n")
        with mock.patch.object(brain, "chat", return_value="**Today** x") as chat:
            brain.do_digest()
        self.assertNotIn("2026-12-07", chat.call_args[0][0])
        self.assertIn("0 notes touched", (TMP / f"01-Daily/{dt.date.today()}.md").read_text())

    def test_weekly_reads_daily_notes_by_date_and_skips_empty_templates(self):
        seen = []
        brain.chat = lambda material, *a, **k: seen.append(material) or "### Done\n- x"
        note("01-Daily/2026-12-08.md", "# 2026-12-08\n## Log\n- \n")            # template only
        note("01-Daily/2026-12-07.md", "# 2026-12-07\n## Log\n- too early\n")  # outside the week
        brain.do_weekly(dt.date(2026, 12, 14))
        self.assertEqual(seen, [])  # nothing written that week: skipped
        note("01-Daily/2026-12-10.md", "# 2026-12-10\n## Log\n- fixed the boiler\n")
        brain.do_weekly(dt.date(2026, 12, 14))
        self.assertIn("fixed the boiler", seen[0])
        self.assertNotIn("too early", seen[0])

    def test_a_failed_catch_up_digest_is_retried_not_skipped(self):
        for d in ("2026-12-07", "2026-12-08"):
            note(f"01-Daily/{d}.md", "# day\n- did things\n")
        ran = []

        def digest(day=None):
            ran.append(str(day))
            if str(day) == "2026-12-07":
                raise RuntimeError("model down")
        with mock.patch.object(brain, "do_digest", digest), \
                mock.patch.object(brain.dt, "datetime", wraps=dt.datetime) as fake:
            fake.now.return_value = dt.datetime(2026, 12, 9, 8, 0)
            note(".brain/state.json", json.dumps({"digest": "2026-12-06", "weekly": "2999-W01"}))
            with mock.patch.dict(brain.CFG, {"git_sync": False}), mock.patch.dict(brain.CFG["backup"], {"enabled": False}):
                class A:
                    once = True
                brain.cmd_run(A)
        self.assertEqual(ran, ["2026-12-07"])  # 12-08 waits, so the cursor stays on the failed day
        self.assertEqual(brain.load_json(TMP / ".brain" / "state.json")["digest"], "2026-12-06")


class SyncConflicts(Base):
    """Two devices change the same note: sync keeps both versions instead of stopping."""

    def setUp(self):
        super().setUp()
        self.real_notify = brain.notify
        brain.notify = lambda *a: None
        self.remote = Path(tempfile.mkdtemp(prefix="brain-remote-")) / "vault.git"
        self.other = self.remote.parent / "other"
        self.addCleanup(shutil.rmtree, self.remote.parent, True)
        self.run_git(None, "init", "-q", "--bare", "-b", "main", str(self.remote))
        self.run_git(TMP, "init", "-q", "-b", "main")
        (TMP / ".gitignore").write_text("99-Private/*\n.brain/\n")
        note("05-Notes/Shared.md", "line one\n")
        note("05-Notes/Theirs gone.md", "mine\n")
        self.run_git(TMP, "add", "-A")
        self.run_git(TMP, "commit", "-q", "-m", "start")
        self.run_git(TMP, "remote", "add", "origin", str(self.remote))
        self.run_git(TMP, "push", "-q", "-u", "origin", "main")
        self.run_git(None, "clone", "-q", str(self.remote), str(self.other))

    def tearDown(self):
        brain.notify = self.real_notify

    def run_git(self, where, *a):
        cmd = ["git"] + (["-C", str(where)] if where else []) + ["-c", "user.name=t", "-c", "user.email=t@t", *a]
        return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout

    def test_both_versions_are_kept_and_sync_goes_on(self):
        (self.other / "05-Notes/Shared.md").write_text("line one, edited on the phone\n")
        (self.other / "05-Notes/Theirs gone.md").unlink()
        (self.other / "05-Notes/From phone.md").write_text("new\n")
        self.run_git(self.other, "add", "-A")
        self.run_git(self.other, "commit", "-q", "-m", "phone")
        self.run_git(self.other, "push", "-q")
        (TMP / "05-Notes/Shared.md").write_text("line one, edited on the Mac\n")
        (TMP / "05-Notes/Theirs gone.md").write_text("mine, edited\n")
        note("05-Notes/Leak.md", "tok" + "en = sk-" + "x" * 30 + "\n")  # held back, stays uncommitted
        brain.git("config", "user.name", "t")
        brain.git("config", "user.email", "t@t")
        brain.do_sync(quiet=True)
        copy = TMP / "05-Notes" / f"Shared (conflict {dt.date.today()}).md"
        self.assertEqual((TMP / "05-Notes/Shared.md").read_text(), "line one, edited on the Mac\n")
        self.assertEqual(copy.read_text(), "line one, edited on the phone\n")
        self.assertEqual((TMP / "05-Notes/Theirs gone.md").read_text(), "mine, edited\n")  # never deleted
        self.assertTrue((TMP / "05-Notes/From phone.md").exists())
        self.assertTrue((TMP / "05-Notes/Leak.md").exists())
        self.assertNotIn("05-Notes/Leak.md", self.run_git(TMP, "ls-files"))
        self.assertEqual(self.run_git(TMP, "status", "--porcelain", "--untracked-files=no"), "")  # merge concluded
        self.assertEqual(self.run_git(TMP, "rev-list", "--count", "@{u}..HEAD").strip(), "0")    # and pushed
        self.assertEqual(brain.doctor()["conflict_copies"], [rel_copy := f"05-Notes/{copy.name}"])
        self.run_git(self.other, "pull", "-q")
        self.assertTrue((self.other / rel_copy).exists())

    def test_a_pull_that_fails_for_another_reason_still_raises(self):
        self.run_git(TMP, "remote", "set-url", "origin", str(self.remote.parent / "missing.git"))
        note("05-Notes/New.md", "x\n")
        brain.git("config", "user.name", "t")
        brain.git("config", "user.email", "t@t")
        with self.assertRaisesRegex(RuntimeError, "git pull failed"):
            brain.do_sync(quiet=True)
        self.assertFalse((TMP / ".git" / "MERGE_HEAD").exists())


class LongNotes(Base):
    def test_excerpt_keeps_opening_outline_and_ending(self):
        self.assertEqual(brain.excerpt("short"), "short")
        text = "Opening words.\n" + "filler line\n" * 600 + "## Middle part\n" + "more\n" * 600 + "Closing words.\n"
        out = brain.excerpt(text)
        self.assertLess(len(out), 6200)
        for part in ("Opening words.", "## Middle part", "Closing words.", "characters left out"):
            self.assertIn(part, out)

    def test_triage_sees_the_end_of_a_long_clipping(self):
        seen = []
        real = brain.chat
        self.addCleanup(setattr, brain, "chat", real)
        brain.chat = lambda prompt, *a, **k: seen.append(prompt) or {
            "title": "T", "type": "note", "tags": ["a", "b"], "summary": "S", "folder": "04-Resources"}
        note("00-Inbox/Clip.md", "Intro\n" + "x\n" * 5000 + "Conclusion: buy a NAS.\n")
        brain.do_inbox()
        self.assertIn("Conclusion: buy a NAS.", seen[0])


class PrivateIndex(Base):
    def test_private_notes_can_be_kept_out_of_the_index(self):
        note("99-Private/Health.md", "# Health\nblood pressure readings\n")
        note("05-Notes/Public.md", "# Public\nreadings of books\n")
        brain.do_index(quiet=True)
        self.assertTrue(any(h["path"].startswith("99-Private/") for h in brain.search("blood pressure", private=True)))
        with mock.patch.dict(brain.CFG, {"index_private": False}):
            brain.do_index(quiet=True)
            self.assertEqual([h for h in brain.search("blood pressure", private=True) if h["path"].startswith("99-")], [])
            self.assertNotIn("99-Private/Health.md", brain.doctor()["not_indexed"])
        with contextlib.closing(brain.db()) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM chunks WHERE text LIKE '%blood%'").fetchone()[0], 0)


class PrefixRebuild(Base):
    def rebuilt(self):
        """Index once; True when that pass rebuilt the index from scratch."""
        said = []
        with mock.patch.object(brain, "log", said.append):
            brain.do_index(quiet=True)
        return any("rebuilding" in m for m in said)

    def set_prefixes(self, value):
        with contextlib.closing(brain.db()) as con:
            con.execute("DELETE FROM meta WHERE key='embed_prefixes'")
            if value is not None:
                con.execute("INSERT INTO meta VALUES('embed_prefixes', ?)", (value,))
            con.commit()

    def test_changed_prefixes_rebuild_the_index_but_old_nomic_indexes_are_kept(self):
        note("05-Notes/A.md", "# A\nalpha\n")
        with mock.patch.dict(brain.CFG, {"embed_model": "nomic-embed-text"}):
            self.assertFalse(self.rebuilt())  # a new index
            self.set_prefixes(None)            # written before the prefixes were recorded: nomic's
            self.assertFalse(self.rebuilt())
        with mock.patch.dict(brain.CFG, {"embed_model": "bge-m3"}):
            self.assertTrue(self.rebuilt())    # model changed
            self.assertFalse(self.rebuilt())
            self.set_prefixes('["search_query: ", "search_document: "]')  # bge-m3 indexed by the old engine
            self.assertTrue(self.rebuilt())    # same model, other prefixes
            self.assertFalse(self.rebuilt())


    def test_another_build_under_the_same_name_rebuilds_the_index(self):
        note("05-Notes/A.md", "# A\nalpha\n")
        build = {"digest": "aaa"}
        with mock.patch.object(brain, "embed_digest", lambda: build["digest"]):
            self.assertFalse(self.rebuilt())   # first build seen is recorded
            self.assertFalse(self.rebuilt())
            build["digest"] = None             # Ollama down: nothing to compare, nothing forgotten
            self.assertFalse(self.rebuilt())
            build["digest"] = "bbb"            # `ollama pull` replaced the model under its name
            self.assertTrue(self.rebuilt())
            self.assertFalse(self.rebuilt())

    def test_embed_digest_reads_the_build_from_ollama(self):
        tags = {"models": [{"name": "other:1b", "digest": "x"}, {"name": brain.CFG["embed_model"], "digest": "abc"}]}
        with mock.patch.object(brain, "ollama", return_value=tags):
            self.assertEqual(brain.embed_digest(), "abc")
        with mock.patch.object(brain, "ollama", side_effect=RuntimeError("down")):
            self.assertIsNone(brain.embed_digest())


class Eval(Base):
    def test_eval_compares_with_your_filing_and_searches_by_summary(self):
        note("05-Notes/Idea.md", "---\ntype: idea\nsummary: Bread rises with wild yeast\n---\nWild yeast makes bread rise.\n")
        note("04-Resources/Book.md", "---\ntype: reference\n---\nA book about networks.\n")
        note("00-Inbox/New.md", "not filed yet\n")
        brain.do_index(quiet=True)
        seen = []
        with mock.patch.object(brain, "chat", side_effect=lambda prompt, *a, **k: seen.append(prompt) or {"folder": "05-Notes"}):
            code, out, _ = cli("eval")
        self.assertEqual(code, 0)
        self.assertEqual(len(seen), 2)  # filed notes only
        self.assertIn("1 of 2 notes put in the folder you chose", out)
        self.assertIn("miss   04-Resources/Book.md  -> suggested 05-Notes", out)
        self.assertIn("1 of 1 notes in the top 5", out)
        self.assertEqual((TMP / "05-Notes/Idea.md").read_text().count("triaged"), 0)  # nothing written
        with mock.patch.object(brain, "chat") as chat:
            code, out, _ = cli("eval", "--search-only")
        chat.assert_not_called()
        self.assertNotIn("triage", out)

    def test_eval_with_nothing_filed_is_a_clear_error(self):
        code, _, err = cli("eval")
        self.assertEqual(code, 1)
        self.assertIn("nothing to measure yet", err)


class EndToEndFindings(Base):
    """Found running every command against the real model on 2026-12-13."""

    def test_mv_keeps_search_on_the_new_path(self):
        note("02-Projects/NAS backup.md", "# NAS\nverified copies on the nas\n")
        brain.do_index(quiet=True)

        class A:
            src, dest = "02-Projects/NAS backup.md", "02-Projects/Copias en el NAS"
        with contextlib.redirect_stdout(io.StringIO()):
            brain.cmd_mv(A)
        self.assertEqual([h["path"] for h in brain.search("verified copies nas")], ["02-Projects/Copias en el NAS.md"])

    def test_search_leaves_out_notes_deleted_since_the_last_pass(self):
        note("05-Notes/Gone.md", "# Gone\nzebra\n")
        brain.do_index(quiet=True)
        (TMP / "05-Notes/Gone.md").unlink()
        self.assertEqual(brain.search("zebra"), [])

    def test_digest_says_which_tasks_are_overdue(self):
        note("01-Daily/2026-12-13.md", "# day\n- [ ] later 📅 2026-12-20\n- [ ] late 📅 2026-12-01\n- [ ] undated\n")
        with mock.patch.object(brain, "chat", return_value="ok") as chat:
            brain.do_digest(dt.date(2026, 12, 13))
        material = chat.call_args[0][0]
        self.assertIn("today is 2026-12-13", material)
        self.assertIn("- late 📅 2026-12-01 (OVERDUE since 2026-12-01)\n- later 📅 2026-12-20 (due 2026-12-20, not yet due)\n- undated", material)


class PrivateFolder(Base):
    """The HomeLab audit of 2026-12-17: 99-Private/ reached git, the backup destination in clear text, and
    doctor's output, which cloud agents read."""

    def git(self, *a):
        return subprocess.run(["git", "-C", str(TMP), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                              capture_output=True, text=True, check=True).stdout

    def init_git(self):
        self.git("init", "-q")
        self.git("config", "user.name", "t")         # do_sync commits with the repository's identity
        self.git("config", "user.email", "t@t")

    def test_doctor_counts_private_problems_without_naming_them(self):
        note("05-Notes/Bank.md", "---\ntype: note\n---\n# Bank\nA public note with enough text, links [[Gone]].\n")
        note("99-Private/Bank.md", "Same name. See [[Dr Alvarez psychiatrist]].\n")
        note("99-Private/Health (conflict 2026-12-01).md", "the other copy\n")
        report = brain.doctor()
        listed = json.dumps({k: v for k, v in report.items() if k != "private"})
        for private_text in ("99-Private", "Alvarez", "Health"):
            self.assertNotIn(private_text, listed)
        self.assertEqual(report["broken_links"], ["05-Notes/Bank.md -> [[Gone]]"])
        for kind in ("broken links: 1", "duplicate names: 1", "conflict copies: 1"):
            self.assertIn(kind, report["private"])
        full = brain.doctor(private=True)
        self.assertIn("99-Private/Bank.md -> [[Dr Alvarez psychiatrist]]", full["broken_links"])
        self.assertEqual(full["duplicate_names"], ["05-Notes/Bank.md = 99-Private/Bank.md"])
        self.assertEqual(full["conflict_copies"], ["99-Private/Health (conflict 2026-12-01).md"])
        self.assertEqual(full["private"], [])

    def test_doctor_on_the_command_line(self):
        note("99-Private/Secret plan.md", "links [[Nowhere at all]]\n")
        code, out, _ = cli("doctor")
        self.assertNotIn("Secret plan", out)
        self.assertNotIn("Nowhere", out)
        self.assertIn("!!  Kinds of problem in 99-Private/", out)
        self.assertIn("broken links: 1", out)
        self.assertEqual(code, 0)  # nothing an agent may fix
        code, out, _ = cli("doctor", "--private")
        self.assertIn("99-Private/Secret plan.md -> [[Nowhere at all]]", out)
        self.assertEqual(code, 1)

    def test_sync_never_commits_the_private_folder_or_the_index(self):
        self.init_git()
        (TMP / ".gitignore").write_text("*.tmp\n")  # a notes folder's own .gitignore, without the seed's rules
        note("05-Notes/Fine.md", "normal\n")
        note("99-Private/.gitkeep", "")
        note("99-Private/Health.md", "the diagnosis\n")
        note("99-Private/Keys.md", "pass" + "word: hunter2hunter2\n")  # a private secret is not named either
        note(".brain/index.sqlite", "chunks of private text")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            brain.do_sync()
        tracked = self.git("ls-files").splitlines()
        self.assertIn("05-Notes/Fine.md", tracked)
        self.assertIn("99-Private/.gitkeep", tracked)
        self.assertEqual([t for t in tracked if t.startswith((".brain/", "99-Private/")) and t != "99-Private/.gitkeep"], [])
        printed = out.getvalue() + (TMP / ".brain" / "held.json").read_text()
        for private_text in ("Health", "Keys", "index.sqlite"):
            self.assertNotIn(private_text, printed)
        self.assertIn("3 file(s) in 99-Private/ or .brain/", printed)

    def test_a_private_note_tracked_before_the_rules_is_not_committed_again(self):
        self.init_git()
        note("99-Private/Old.md", "first version\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "before the rules")
        (TMP / ".gitignore").write_text("99-Private/*\n!99-Private/.gitkeep\n.brain/\n")
        note("99-Private/Old.md", "second version, more private\n")
        brain.do_sync(quiet=True)
        self.assertEqual(self.git("show", "HEAD:99-Private/Old.md"), "first version\n")
        self.assertIn(".gitignore", self.git("show", "--name-only", "--format=", "HEAD"))

    @unittest.skipUnless(shutil.which("openssl"), "needs openssl")
    def test_an_archive_made_before_encryption_never_reaches_the_destination(self):
        note("05-Notes/Bread.md", "# Bread\n")
        note("99-Private/Bank.md", "the cat's birthday\n")
        brain.do_backup()  # no destination yet: a clear archive waits in staging
        (clear,) = brain.archives(brain.staging_dir())
        older = clear.with_name(f"{TMP.name}-20261201-090000.tar.gz")  # a day of its own, so retention would keep it
        clear.rename(older)
        brain.sidecar(clear).rename(brain.sidecar(older))
        nas = STAGE / "nas" / "vault"
        brain.CFG["backup"].update(destination=str(nas), encrypt=True)
        os.environ["BRAIN_BACKUP_PASS"] = "correct horse"
        brain.do_backup()  # nothing changed, but the newest archive is clear, so an encrypted one is made
        on_nas = [p.name for p in brain.archives(nas)]
        self.assertEqual(len(on_nas), 1)
        self.assertTrue(on_nas[0].endswith(".tar.gz.enc"))
        self.assertTrue(older.exists())  # left in staging for you to delete, never copied
        self.assertIn("1 unencrypted archive(s)", " ".join(text for _, text in brain.backup_problems()))


if __name__ == "__main__":
    unittest.main()
