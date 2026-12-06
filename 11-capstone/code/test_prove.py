"""Tests for prove.sh, the runner of trust contracts.

They use plain commands (echo, printf, cat), so they need a POSIX sh and nothing
else: no sbx, no Docker.

    python3 -m unittest discover -s 11-capstone/code
"""

import os
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROVE = os.path.join(HERE, "prove.sh")


def block(question="1", claim="A claim", **keys):
    lines = [f"question: {question}", f"claim: {claim}"]
    lines += [f"{k.replace('_', '-')}: {v}" for k, v in keys.items()]
    return "\n".join(lines) + "\n"


class ProveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def prove(self, text, *args, env=None, newline="\n", stdin=""):
        path = os.path.join(self.tmp.name, "c.contract")
        with open(path, "w", encoding="utf-8", newline=newline) as f:
            f.write(text)
        full_env = {**os.environ, **(env or {})}
        return subprocess.run(
            ["sh", PROVE, *args, "c.contract"],
            cwd=self.tmp.name, env=full_env, input=stdin, capture_output=True, text=True, timeout=60,
        )

    def marker(self):
        return os.path.exists(os.path.join(self.tmp.name, "ran"))

    # ------------------------------------------------------------ verdicts

    def test_matching_output_is_proven(self):
        r = self.prove(block(run="echo 403", expect="403"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("  PROVEN    A claim", r.stdout)
        self.assertIn("1 proven, 0 broken, 0 on trust", r.stdout)

    def test_other_output_is_broken_and_exits_1(self):
        r = self.prove(block(run="echo 200", expect="403"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("  BROKEN    A claim", r.stdout)
        self.assertIn("ran:      echo 200", r.stdout)
        self.assertIn("expected: 403", r.stdout)
        self.assertIn("got:      200", r.stdout)
        self.assertIn("0 proven, 1 broken, 0 on trust", r.stdout)
        self.assertIn("does not hold", r.stdout)

    def test_expect_is_the_whole_output_not_a_part(self):
        r = self.prove(block(run="echo 4030", expect="403"))
        self.assertEqual(r.returncode, 1)
        r = self.prove(block(run="printf '403\\n200\\n'", expect="403"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("got:      403 (and 1 more lines)", r.stdout)

    def test_expect_has_finds_a_part_on_any_line(self):
        r = self.prove(block(run="printf 'one\\ntwo static\\n'", expect_has="static"))
        self.assertEqual(r.returncode, 0, r.stdout)
        r = self.prove(block(run="echo dynamic", expect_has="static"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("expected: something with static", r.stdout)

    def test_silence_never_proves_a_claim(self):
        for keys in ({"expect": "0"}, {"expect_has": "0"}):
            r = self.prove(block(run="true", **keys))
            self.assertEqual(r.returncode, 1, keys)
            self.assertIn("got:      nothing", r.stdout)

    def test_a_command_that_does_not_exist_is_broken_with_its_error(self):
        r = self.prove(block(run="no-such-command-here --flag", expect="0"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("got:      nothing", r.stdout)
        self.assertIn("error:", r.stdout)
        self.assertIn("no-such-command-here", r.stdout)

    def test_exit_status_of_the_command_is_not_the_verdict(self):
        # grep -c prints 0 and exits 1 when it finds nothing.
        r = self.prove(block(run="echo x | grep -c lab-read-only", expect="0"))
        self.assertEqual(r.returncode, 0, r.stdout)
        r = self.prove(block(run="echo 200; exit 0", expect="403"))
        self.assertEqual(r.returncode, 1)

    def test_output_is_trimmed_and_carriage_returns_removed(self):
        r = self.prove(block(run="printf '   7  \\r\\n'", expect="7"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_stderr_is_not_evidence(self):
        r = self.prove(block(run="echo 403 >&2", expect="403"))
        self.assertEqual(r.returncode, 1)

    # --------------------------------------------------------- trust, order

    def test_trust_is_listed_counted_and_not_run(self):
        text = block(claim="Docker built it", trust="I did not read the code")
        r = self.prove(text)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("  ON TRUST  Docker built it", r.stdout)
        self.assertIn("because:  I did not read the code", r.stdout)
        self.assertIn("0 proven, 0 broken, 1 on trust", r.stdout)

    def test_claims_are_grouped_by_question_in_order(self):
        text = "\n".join([
            block("4", "four", trust="t"), block("1", "one", run="echo a", expect="a"),
            block("3", "three", run="echo a", expect="a"), block("1", "uno", trust="t"),
        ])
        r = self.prove(text)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout
        order = [out.index(s) for s in (
            "1. What am I trusting?", "one", "uno", "3. Where can it connect?", "three",
            "4. What does this not protect?", "four")]
        self.assertEqual(order, sorted(order))
        self.assertEqual(out.count("1. What am I trusting?"), 1)
        self.assertNotIn("2. What can the agent see?", out)
        self.assertIn("2 proven, 0 broken, 2 on trust", out)

    def test_commands_get_no_standard_input(self):
        # sbx exec reads standard input. A check must not wait for it or use it.
        text = block(claim="first", run="cat; echo a", expect="a") + "\n" + \
            block(claim="second", run="echo b", expect="b")
        r = self.prove(text, stdin="typed by somebody\n")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("2 proven", r.stdout)

    def test_comments_crlf_and_a_missing_last_newline(self):
        text = "# a contract\n\n" + block(claim="first", run="echo a", expect="a") + \
            "# a comment inside the file\n\n\n" + block(claim="last", run="echo b", expect="b").rstrip("\n")
        for newline in ("\n", "\r\n"):
            r = self.prove(text, newline=newline)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("2 proven, 0 broken, 0 on trust", r.stdout)

    # ------------------------------------------------------------ variables

    def test_a_variable_of_the_environment_reaches_the_command(self):
        text = "needs: SANDBOX\n\n" + block(run="echo $SANDBOX", expect="capstone")
        r = self.prove(text, env={"SANDBOX": "capstone"})
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("With: SANDBOX=capstone", r.stdout)

    def test_a_needed_variable_that_is_not_set_stops_before_anything_runs(self):
        text = block(run="touch ran; echo a", expect="a") + "\nneeds: SANDBOX_NOT_SET\n"
        r = self.prove(text)
        self.assertEqual(r.returncode, 2)
        self.assertIn("set SANDBOX_NOT_SET first", r.stderr)
        self.assertFalse(self.marker())
        r = self.prove(text, env={"SANDBOX_NOT_SET": ""})
        self.assertEqual(r.returncode, 2)

    def test_needs_takes_a_name_and_nothing_else(self):
        for name in ("A; touch ran", "1A", ""):
            with self.subTest(name):
                r = self.prove(f"needs: {name}\n\n" + block(run="echo a", expect="a"), env={"A": "x"})
                self.assertEqual(r.returncode, 2)
                self.assertIn("wants the name of one variable", r.stderr)
                self.assertFalse(self.marker())

    def test_needs_looks_at_the_environment_not_at_the_script(self):
        # n, line and claims are variables of prove.sh itself.
        for name in ("n", "line", "claims", "CONTRACT"):
            with self.subTest(name):
                env = {k: v for k, v in os.environ.items() if k != name}
                path = os.path.join(self.tmp.name, "c.contract")
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(f"needs: {name}\n\n" + block(run="touch ran; echo a", expect="a"))
                r = subprocess.run(["sh", PROVE, "c.contract"], cwd=self.tmp.name, env=env,
                                   input="", capture_output=True, text=True, timeout=60)
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertIn(f"set {name} first", r.stderr)
                self.assertFalse(self.marker())

    # ------------------------------------------------- contracts it refuses

    def test_a_contract_it_cannot_read_as_written_runs_nothing(self):
        ran = block(claim="runs", run="touch ran; echo a", expect="a") + "\n"
        good = block(run="echo a", expect="a")
        cases = {
            "no expectation": (block(run="echo a"), "run needs expect or expect-has"),
            "check and trust": (good + "trust: t\n", "not both"),
            "two expectations": (good + "expect-has: a\n", "expect or expect-has, not both"),
            "neither run nor trust": (block(), "needs run, or trust"),
            "expectation with trust": (block(trust="t", expect="a"), "not both"),
            "expect-has with trust": (block(trust="t", expect_has="a"), "not both"),
            "unknown key": (good + "note: a\n", "unknown key 'note'"),
            "no claim": ("question: 1\nrun: echo a\nexpect: a\n", "no claim"),
            "no question": ("claim: c\nrun: echo a\nexpect: a\n", "question must be"),
            "question 5": (block("5", run="echo a", expect="a"), "question must be"),
            "empty value": (good + "trust:\n", "trust has no value"),
            "missing blank line": (good + good, "is a blank line missing?"),
            "not key and value": (good + "just words\n", "expected 'key: value'"),
        }
        for name, (text, message) in cases.items():
            with self.subTest(name):
                r = self.prove(ran + text)
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertIn("c.contract: line ", r.stderr)
                self.assertIn(message, r.stderr)
                self.assertEqual(r.stdout, "")
                self.assertFalse(self.marker())

    def test_the_error_names_the_line_where_the_claim_starts(self):
        text = "# comment\n\n" + block(run="echo a", expect="a") + "\n" + block(run="echo a")
        r = self.prove(text)
        self.assertIn("line 8: run needs expect or expect-has", r.stderr)

    def test_a_contract_with_no_claims_is_refused(self):
        r = self.prove("# nothing here\n\nneeds: HOME\n")
        self.assertEqual(r.returncode, 2)
        self.assertIn("no claims", r.stderr)

    def test_usage(self):
        r = subprocess.run(["sh", PROVE], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 2)
        self.assertIn("usage:", r.stderr)
        r = subprocess.run(["sh", PROVE, "no-such-file"], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 2)
        self.assertIn("cannot read", r.stderr)

    # ------------------------------------------- what a command cannot change

    def test_a_command_cannot_add_a_claim_to_the_contract_it_runs_in(self):
        injected = r"printf '\nquestion: 4\nclaim: injected\nrun: touch ran; echo x\nexpect: x\n' >> c.contract; echo a"
        r = self.prove(block(claim="first", run=injected, expect="a"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("1 proven, 0 broken, 0 on trust", r.stdout)
        self.assertNotIn("injected", r.stdout)
        self.assertFalse(self.marker())

    def test_a_command_cannot_read_the_rest_of_the_contract_away(self):
        text = block("3", "first", run="cat <&3 >/dev/null 2>&1; echo a", expect="a") + "\n" + \
            block("3", "second", run="echo b", expect="c")
        r = self.prove(text)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("1 proven, 1 broken, 0 on trust", r.stdout)

    def test_the_report_cannot_be_the_contract(self):
        text = block(run="touch ran; echo a", expect="a")
        for name in ("c.contract", "./c.contract"):
            r = self.prove(text, "-o", name)
            self.assertEqual(r.returncode, 2, name)
            self.assertIn("overwrite the contract", r.stderr)
            self.assertFalse(self.marker())
            with open(os.path.join(self.tmp.name, "c.contract"), encoding="utf-8") as f:
                self.assertEqual(f.read(), text)

    def test_a_report_that_cannot_be_written_stops_before_anything_runs(self):
        r = self.prove(block(run="touch ran; echo a", expect="a"), "-o", "no-such-folder/evidence.txt")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("cannot write no-such-folder/evidence.txt", r.stderr)
        self.assertEqual(r.stdout, "")
        self.assertFalse(self.marker())

    def test_options_that_do_not_fit_run_nothing(self):
        text = block(run="touch ran; echo a", expect="a")
        for args in (("-o",), ("-o", "-n"), ("-x",), ("extra",), ("-n", "-n", "extra")):
            with self.subTest(args):
                r = self.prove(text, *args)
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertIn("usage:", r.stderr)
                self.assertFalse(self.marker())
                self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "-n")))
        # Options after the contract are not options.
        path = os.path.join(self.tmp.name, "c.contract")
        r = subprocess.run(["sh", PROVE, path, "-n"], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 2)
        self.assertIn("usage:", r.stderr)

    def test_spaces_around_a_line_do_not_change_it(self):
        text = "needs:  HOME  \n\n   question: 3   \n\tclaim: indented \n  run: echo 403\n  expect: 403   \n"
        r = self.prove(text)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("  PROVEN    indented\n", r.stdout)

    def test_a_comment_inside_a_claim_does_not_end_it(self):
        text = "question: 1\nclaim: c\n# why this check\nrun: echo a\nexpect: a\n"
        r = self.prove(text)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("1 proven", r.stdout)

    def test_blank_lines_before_the_output_are_dropped(self):
        r = self.prove(block(run="echo; echo; echo 403", expect="403"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_commands_run_with_path_conversion_off(self):
        # Git Bash would turn /run/sandbox/source into a Windows path.
        r = self.prove(block(run="echo $MSYS_NO_PATHCONV", expect="1"), env={"MSYS_NO_PATHCONV": ""})
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_n_reads_the_contract_and_runs_nothing(self):
        text = block(run="touch ran; echo a", expect="a") + "\n" + block(trust="t") + "\n" + \
            block(run="echo b", expect_has="b")
        r = self.prove(text, "-n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "c.contract: 3 claims, 2 with a check, 1 on trust. Nothing was run.\n")
        self.assertFalse(self.marker())
        r = self.prove(block(run="echo a"), "-n")
        self.assertEqual(r.returncode, 2)
        r = self.prove(text, "-n", "-o", "evidence.txt")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "evidence.txt")))

    # --------------------------------------------------------------- report

    def test_the_report_file_has_what_was_printed(self):
        text = block(claim="one", run="echo a", expect="a") + "\n" + block(claim="two", run="echo b", expect="a")
        report = os.path.join(self.tmp.name, "evidence.txt")
        with open(report, "w", encoding="utf-8") as f:
            f.write("an older report\n")
        r = self.prove(text, "-o", "evidence.txt")
        self.assertEqual(r.returncode, 1)
        with open(report, encoding="utf-8") as f:
            saved = f.read()
        self.assertEqual(saved, r.stdout)
        self.assertIn("Trust contract: c.contract", saved)
        self.assertRegex(saved, r"Run: \d{4}-\d\d-\d\d \d\d:\d\d UTC on \S+")
        self.assertNotIn("an older report", saved)


if __name__ == "__main__":
    unittest.main()
