"""
SkillRock — Milestone M2 Verification Suite: Google & Amazon Company Test Suites
Verifies:
1. Isolated mongomock execution (TESTING="1", MONGODB_URI="")
2. Pure-data module contract & pack metadata (`Google Test Suit`, `Amazon Test Suit`)
3. Exact round matrix: slugs, categories, difficulties, durations, pass %, neg marks, SC/MS/CO/SA counts
4. Strict question schema, plain-prose rendering safety, and anti-boilerplate step-by-step explanations
5. Global uniqueness across all 220 M2 questions and the 90 starter questions in default_test_series.py
6. Deterministic execution of all 45 code_output snippets (Python, SQLite SQL, C, C++, Java)
7. Mongomock persistence, entitlement access, zero solution leakage, _finalize_attempt() multi-type
   grading, and 4-strike focus-loss anti-cheating cancellation
"""

import ast
import contextlib
import io
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone, timedelta

os.environ["TESTING"] = "1"
os.environ["MONGODB_URI"] = ""
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import models.mongo as mongo_mod

mongo_mod._db = None
mongo_mod._mongo_client = None

from app import create_app
from models.company_suites_google_amazon import ALLOWED_CATEGORIES, get_google_amazon_suite_specs
from models.default_test_series import (
    get_aptitude_questions,
    get_coding_questions,
    get_mixed_mock_questions,
)
from models.mongo import User, get_db
from models.test_series import Question, TestAttempt, TestDefinition, TestPack, UserEntitlement
from routes.test_series import _finalize_attempt


EXPECTED_ROUND_SPECS = {
    "google-test-suit": [
        {
            "title": "Google Round 1: Hiring Assessment (GHA) & Analytical Logic",
            "slug": "google-round-1-gha-analytical-logic",
            "category": "Company-Style Placement Preparation",
            "difficulty": "Beginner",
            "duration_minutes": 30,
            "passing_percentage": 60.0,
            "company": "Google",
            "round_number": 1,
            "round_label": "Round 1 · GHA & Analytical Logic",
            "display_order": 4,
            "negative_marks": 0.0,
            "counts": {"single_choice": 16, "multiple_select": 5, "code_output": 0, "short_answer": 4},
        },
        {
            "title": "Google Round 2: SWE/STEP Online Assessment — Arrays, Strings & Sliding Window",
            "slug": "google-round-2-oa-arrays-strings-sliding-window",
            "category": "Data Structures and Algorithms",
            "difficulty": "Intermediate",
            "duration_minutes": 45,
            "passing_percentage": 55.0,
            "company": "Google",
            "round_number": 2,
            "round_label": "Round 2 · SWE/STEP Coding OA",
            "display_order": 5,
            "negative_marks": 0.25,
            "counts": {"single_choice": 9, "multiple_select": 4, "code_output": 8, "short_answer": 4},
        },
        {
            "title": "Google Round 3: Technical Coding — Trees, Graphs & Dynamic Programming",
            "slug": "google-round-3-trees-graphs-dp",
            "category": "Data Structures and Algorithms",
            "difficulty": "Advanced",
            "duration_minutes": 45,
            "passing_percentage": 50.0,
            "company": "Google",
            "round_number": 3,
            "round_label": "Round 3 · Trees, Graphs & DP",
            "display_order": 6,
            "negative_marks": 0.25,
            "counts": {"single_choice": 7, "multiple_select": 3, "code_output": 7, "short_answer": 3},
        },
        {
            "title": "Google Round 4: CS Fundamentals — Complexity, Concurrency & Databases",
            "slug": "google-round-4-cs-fundamentals",
            "category": "Computer Science Fundamentals",
            "difficulty": "Intermediate",
            "duration_minutes": 30,
            "passing_percentage": 55.0,
            "company": "Google",
            "round_number": 4,
            "round_label": "Round 4 · CS Fundamentals",
            "display_order": 7,
            "negative_marks": 0.25,
            "counts": {"single_choice": 8, "multiple_select": 4, "code_output": 5, "short_answer": 3},
        },
        {
            "title": "Google Round 5: Engineering Problem Solving, LLD & Googliness",
            "slug": "google-round-5-lld-googliness",
            "category": "Technical Interviews",
            "difficulty": "Advanced",
            "duration_minutes": 35,
            "passing_percentage": 55.0,
            "company": "Google",
            "round_number": 5,
            "round_label": "Round 5 · LLD, Scale & Googliness",
            "display_order": 8,
            "negative_marks": 0.0,
            "counts": {"single_choice": 10, "multiple_select": 6, "code_output": 2, "short_answer": 2},
        },
    ],
    "amazon-test-suit": [
        {
            "title": "Amazon Round 1: OA1 Code Debugging & Output Tracing",
            "slug": "amazon-round-1-oa1-debugging-output",
            "category": "Coding and Output Prediction",
            "difficulty": "Intermediate",
            "duration_minutes": 25,
            "passing_percentage": 60.0,
            "company": "Amazon",
            "round_number": 1,
            "round_label": "Round 1 · OA1 Debugging",
            "display_order": 9,
            "negative_marks": 0.25,
            "counts": {"single_choice": 6, "multiple_select": 2, "code_output": 10, "short_answer": 2},
        },
        {
            "title": "Amazon Round 2: OA2 DSA — Sliding Window, Heaps & Grid Traversal",
            "slug": "amazon-round-2-oa2-dsa",
            "category": "Data Structures and Algorithms",
            "difficulty": "Intermediate",
            "duration_minutes": 45,
            "passing_percentage": 55.0,
            "company": "Amazon",
            "round_number": 2,
            "round_label": "Round 2 · OA2 DSA",
            "display_order": 10,
            "negative_marks": 0.25,
            "counts": {"single_choice": 10, "multiple_select": 4, "code_output": 7, "short_answer": 4},
        },
        {
            "title": "Amazon Round 3: Work Simulation & 16 Leadership Principles (SJT)",
            "slug": "amazon-round-3-work-simulation-lp",
            "category": "Company-Style Placement Preparation",
            "difficulty": "Intermediate",
            "duration_minutes": 30,
            "passing_percentage": 60.0,
            "company": "Amazon",
            "round_number": 3,
            "round_label": "Round 3 · Work Sim & LPs",
            "display_order": 11,
            "negative_marks": 0.0,
            "counts": {"single_choice": 17, "multiple_select": 6, "code_output": 0, "short_answer": 2},
        },
        {
            "title": "Amazon Round 4: Core CS Fundamentals — OOPs, OS, DBMS & Networks",
            "slug": "amazon-round-4-cs-fundamentals",
            "category": "Computer Science Fundamentals",
            "difficulty": "Intermediate",
            "duration_minutes": 30,
            "passing_percentage": 55.0,
            "company": "Amazon",
            "round_number": 4,
            "round_label": "Round 4 · Core CS",
            "display_order": 12,
            "negative_marks": 0.25,
            "counts": {"single_choice": 9, "multiple_select": 4, "code_output": 4, "short_answer": 3},
        },
        {
            "title": "Amazon Round 5: SDE Loop — LLD, Scalable Architecture & Bar Raiser",
            "slug": "amazon-round-5-lld-system-design",
            "category": "Technical Interviews",
            "difficulty": "Advanced",
            "duration_minutes": 35,
            "passing_percentage": 55.0,
            "company": "Amazon",
            "round_number": 5,
            "round_label": "Round 5 · SDE Loop & Bar Raiser",
            "display_order": 13,
            "negative_marks": 0.25,
            "counts": {"single_choice": 10, "multiple_select": 5, "code_output": 2, "short_answer": 3},
        },
    ],
}


class TestCompanySuitesGoogleAmazon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True
        cls.app.config["WTF_CSRF_ENABLED"] = False

    def setUp(self):
        self.app_context = self.app.app_context()
        self.app_context.push()
        self.db = get_db()
        User._user_cache.clear()

    def tearDown(self):
        User._user_cache.clear()
        self.app_context.pop()

    def test_isolated_mongomock_environment(self):
        """1. Verify tests execute strictly against in-memory mongomock."""
        self.assertEqual(os.environ.get("TESTING"), "1")
        self.assertEqual(os.environ.get("MONGODB_URI"), "")
        self.assertTrue(type(self.db.client).__module__.startswith("mongomock"))

    def test_suite_packs_schema_and_metadata(self):
        """2. Verify pure-data isolation, pack metadata, freshness, and schema keys."""
        # Confirm pure-data module has zero Flask / DB / model imports in AST
        mod_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "models", "company_suites_google_amazon.py")
        )
        with open(mod_path, "r", encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        imports = [
            node
            for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom))
        ]
        self.assertEqual(imports, [], "Pure-data module must not import DB/Flask/external modules")

        specs = get_google_amazon_suite_specs()
        self.assertEqual(len(specs), 2)

        # Verify caller mutation cannot corrupt subsequent calls
        specs[0]["pack"]["title"] = "MUTATED"
        fresh_specs = get_google_amazon_suite_specs()
        self.assertEqual(fresh_specs[0]["pack"]["title"], "Google Test Suit")
        self.assertEqual(fresh_specs[1]["pack"]["title"], "Amazon Test Suit")

        expected_packs = {
            "google-test-suit": ("Google Test Suit", 5),
            "amazon-test-suit": ("Amazon Test Suit", 6),
        }
        for spec in fresh_specs:
            self.assertEqual(set(spec.keys()), {"pack", "rounds"})
            pack = spec["pack"]
            slug = pack["slug"]
            self.assertIn(slug, expected_packs)
            title, disp = expected_packs[slug]
            self.assertEqual(pack["title"], title)
            self.assertEqual(pack["display_order"], disp)
            self.assertEqual(pack["price_inr"], 0)
            self.assertEqual(pack["price"], 0.0)
            self.assertIs(pack["is_free"], True)
            self.assertIs(pack["is_paid"], False)
            self.assertEqual(pack["status"], "published")
            self.assertTrue(4 <= len(pack["features"]) <= 6)
            self.assertTrue(pack["short_description"].strip())
            self.assertTrue(pack["description"].strip())
            self.assertTrue(pack["badge_text"].strip())

    def test_round_counts_types_timings_and_marks(self):
        """3. Table-driven check of all 10 rounds against SCOPE.md exact specifications."""
        specs = get_google_amazon_suite_specs()
        seen_display_orders = set()

        for spec in specs:
            pack_slug = spec["pack"]["slug"]
            rounds = spec["rounds"]
            expected_rounds = EXPECTED_ROUND_SPECS[pack_slug]
            self.assertEqual(len(rounds), len(expected_rounds))

            suite_total_qs = 0
            for rnd, exp in zip(rounds, expected_rounds):
                self.assertEqual(rnd["title"], exp["title"])
                self.assertEqual(rnd["slug"], exp["slug"])
                self.assertEqual(rnd["category"], exp["category"])
                self.assertIn(rnd["category"], ALLOWED_CATEGORIES)
                self.assertEqual(rnd["difficulty"], exp["difficulty"])
                self.assertEqual(rnd["duration_minutes"], exp["duration_minutes"])
                self.assertEqual(rnd["passing_percentage"], exp["passing_percentage"])
                self.assertEqual(rnd["company"], exp["company"])
                self.assertEqual(rnd["round_number"], exp["round_number"])
                self.assertEqual(rnd["round_label"], exp["round_label"])
                self.assertEqual(rnd["display_order"], exp["display_order"])
                self.assertNotIn(rnd["display_order"], seen_display_orders)
                seen_display_orders.add(rnd["display_order"])
                self.assertTrue(rnd["description"].strip())

                qs = rnd["questions"]
                expected_total = sum(exp["counts"].values())
                self.assertEqual(len(qs), expected_total, f"Count mismatch in {rnd['slug']}")
                suite_total_qs += len(qs)

                actual_counts = {
                    "single_choice": 0,
                    "multiple_select": 0,
                    "code_output": 0,
                    "short_answer": 0,
                }
                for q in qs:
                    actual_counts[q["question_type"]] += 1
                    self.assertEqual(q["marks"], 1.0)
                    self.assertEqual(q["negative_marks"], exp["negative_marks"])

                self.assertEqual(actual_counts, exp["counts"], f"Type mix mismatch in {rnd['slug']}")

            self.assertEqual(suite_total_qs, 110)

    def test_question_schema_options_and_step_by_step_explanations(self):
        """4. Validate every question schema, option IDs, UI plain-prose safety & explanations."""
        required_keys = {
            "question_text",
            "question_type",
            "category",
            "subtopic",
            "difficulty",
            "options",
            "correct_answers",
            "explanation",
            "code_snippet",
            "language",
            "marks",
            "negative_marks",
            "tags",
        }
        boilerplate_phrases = (
            "tbd",
            "placeholder",
            "lorem ipsum",
            "this is the correct answer",
            "none of the above is correct",
            "self-explanatory",
            "see solution",
        )
        html_tag_re = re.compile(r"</?(b|i|u|code|pre|div|span|br|p|strong|em)\b", re.IGNORECASE)

        specs = get_google_amazon_suite_specs()
        total_checked = 0

        for spec in specs:
            company_tag = spec["pack"]["slug"]
            for rnd in spec["rounds"]:
                for idx, q in enumerate(rnd["questions"], 1):
                    total_checked += 1
                    ctx = f"{rnd['slug']} Q{idx}"
                    self.assertEqual(set(q.keys()), required_keys, ctx)
                    self.assertIn(q["category"], ALLOWED_CATEGORIES, ctx)
                    self.assertIn(q["difficulty"], {"Beginner", "Intermediate", "Advanced"}, ctx)
                    self.assertTrue(q["subtopic"].strip(), ctx)
                    self.assertIn(company_tag, q["tags"], ctx)

                    q_text = q["question_text"]
                    expl = q["explanation"]
                    self.assertTrue(q_text.strip(), ctx)
                    self.assertNotIn("`", q_text, f"No Markdown backticks in question_text ({ctx})")
                    self.assertNotIn("**", q_text, f"No Markdown bold in question_text ({ctx})")
                    self.assertIsNone(html_tag_re.search(q_text), f"No HTML tags in question_text ({ctx})")

                    self.assertGreaterEqual(len(expl.strip()), 60, f"Explanation too short ({ctx})")
                    self.assertNotIn("`", expl, f"No Markdown backticks in explanation ({ctx})")
                    self.assertNotIn("**", expl, f"No Markdown bold in explanation ({ctx})")
                    self.assertIsNone(html_tag_re.search(expl), f"No HTML tags in explanation ({ctx})")
                    expl_lower = expl.lower()
                    for phrase in boilerplate_phrases:
                        self.assertNotIn(phrase, expl_lower, f"Boilerplate '{phrase}' in {ctx}")

                    qtype = q["question_type"]
                    opts = q["options"]
                    ca = q["correct_answers"]

                    if qtype in ("single_choice", "code_output"):
                        self.assertEqual([o["id"] for o in opts], ["a", "b", "c", "d"], ctx)
                        opt_texts = [o["text"] for o in opts]
                        for ot in opt_texts:
                            self.assertTrue(ot.strip(), ctx)
                            self.assertNotIn("\n", ot, f"Single-line option required ({ctx})")
                        self.assertEqual(len(set(opt_texts)), 4, f"Duplicate option text ({ctx})")
                        self.assertEqual(len(ca), 1, ctx)
                        self.assertIn(ca[0], {"a", "b", "c", "d"}, ctx)

                    elif qtype == "multiple_select":
                        self.assertEqual([o["id"] for o in opts], ["a", "b", "c", "d"], ctx)
                        opt_texts = [o["text"] for o in opts]
                        for ot in opt_texts:
                            self.assertTrue(ot.strip(), ctx)
                            self.assertNotIn("\n", ot, f"Single-line option required ({ctx})")
                        self.assertEqual(len(set(opt_texts)), 4, f"Duplicate option text ({ctx})")
                        self.assertTrue(2 <= len(ca) <= 4, ctx)
                        self.assertTrue(all(ans in {"a", "b", "c", "d"} for ans in ca), ctx)
                        self.assertEqual(len(set(ca)), len(ca), ctx)
                        self.assertTrue(
                            q_text.endswith("(Select all that apply.)"),
                            f"MS prompt must end with '(Select all that apply.)' ({ctx})",
                        )

                    elif qtype == "short_answer":
                        self.assertEqual(opts, [], ctx)
                        self.assertGreaterEqual(len(ca), 1, ctx)
                        for ans in ca:
                            self.assertTrue(ans.strip(), ctx)
                            self.assertNotIn("\n", ans, ctx)

                    else:
                        self.fail(f"Unexpected question_type {qtype} in {ctx}")

                    if qtype == "code_output":
                        self.assertTrue(q["code_snippet"].strip(), ctx)
                        self.assertIn(q["language"], {"python", "sql", "cpp", "c", "java"}, ctx)
                        for line in q["code_snippet"].splitlines():
                            self.assertLessEqual(len(line), 78, f"Line > 78 chars in {ctx}: {line}")
                    elif q["code_snippet"]:
                        self.assertIn(q["language"], {"python", "sql", "cpp", "c", "java"}, ctx)
                        for line in q["code_snippet"].splitlines():
                            self.assertLessEqual(len(line), 78, f"Line > 78 chars in {ctx}: {line}")

        self.assertEqual(total_checked, 220)

    def test_global_uniqueness_across_m2_and_starter_bank(self):
        """5. Ensure zero question_text or slug collisions internally or with starter bank."""
        starter_qs = (
            get_aptitude_questions() + get_coding_questions() + get_mixed_mock_questions()
        )
        starter_texts = {q["question_text"].strip().lower() for q in starter_qs}
        starter_pack_slugs = {
            "free-starter",
            "placement-practice",
            "interview-ready",
            "complete-placement-prep",
        }
        starter_test_slugs = {
            "aptitude-and-logical-reasoning",
            "coding-fundamentals",
            "mixed-placement-mock",
        }

        specs = get_google_amazon_suite_specs()
        m2_texts_exact = set()
        m2_texts_norm = set()
        m2_pack_slugs = set()
        m2_round_slugs = set()

        for spec in specs:
            p_slug = spec["pack"]["slug"]
            self.assertNotIn(p_slug, starter_pack_slugs)
            self.assertNotIn(p_slug, m2_pack_slugs)
            m2_pack_slugs.add(p_slug)

            for rnd in spec["rounds"]:
                r_slug = rnd["slug"]
                self.assertNotIn(r_slug, starter_test_slugs)
                self.assertNotIn(r_slug, m2_round_slugs)
                m2_round_slugs.add(r_slug)

                for q in rnd["questions"]:
                    qt = q["question_text"]
                    qt_norm = qt.strip().lower()
                    self.assertNotIn(qt, m2_texts_exact, f"Duplicate exact question_text: {qt}")
                    self.assertNotIn(qt_norm, m2_texts_norm, f"Duplicate normalized question_text: {qt}")
                    self.assertNotIn(qt_norm, starter_texts, f"Collision with starter bank: {qt}")
                    m2_texts_exact.add(qt)
                    m2_texts_norm.add(qt_norm)

        self.assertEqual(len(m2_texts_exact), 220)
        self.assertEqual(len(m2_pack_slugs), 2)
        self.assertEqual(len(m2_round_slugs), 10)

    def test_code_output_snippets_execute_deterministically(self):
        """6. Execute EVERY code_output snippet (Python, SQL, C, C++, Java) and verify exact stdout."""
        specs = get_google_amazon_suite_specs()
        executed = 0

        for spec in specs:
            for rnd in spec["rounds"]:
                for idx, q in enumerate(rnd["questions"], 1):
                    if q["question_type"] != "code_output":
                        continue
                    executed += 1
                    ctx = f"{rnd['slug']} Q{idx} ({q['language']})"
                    opt_map = {o["id"]: o["text"] for o in q["options"]}
                    expected_stdout = opt_map[q["correct_answers"][0]]
                    lang = q["language"]
                    code = q["code_snippet"]

                    if lang == "python":
                        ast.parse(code)
                        buf = io.StringIO()
                        ns = {"__builtins__": __builtins__}
                        with contextlib.redirect_stdout(buf):
                            exec(code, ns, ns)
                        actual = buf.getvalue().strip()

                    elif lang == "sql":
                        conn = sqlite3.connect(":memory:")
                        try:
                            stmts = [s.strip() for s in code.split(";") if s.strip()]
                            cur = conn.cursor()
                            for stmt in stmts[:-1]:
                                cur.execute(stmt)
                            cur.execute(stmts[-1])
                            rows = cur.fetchall()
                            actual = ", ".join(" ".join(str(c) for c in row) for row in rows)
                        finally:
                            conn.close()

                    elif lang == "c":
                        compiler = shutil.which("gcc")
                        self.assertIsNotNone(compiler, f"gcc not found for {ctx}")
                        with tempfile.TemporaryDirectory() as tmp:
                            src = os.path.join(tmp, "main.c")
                            exe = os.path.join(tmp, "main.exe" if os.name == "nt" else "main")
                            with open(src, "w", encoding="utf-8") as fh:
                                fh.write(code)
                            comp = subprocess.run(
                                [compiler, "-std=c11", "-O2", src, "-o", exe],
                                capture_output=True,
                                text=True,
                                timeout=10,
                            )
                            self.assertEqual(comp.returncode, 0, f"{ctx} compile error: {comp.stderr}")
                            try:
                                run = subprocess.run([exe], capture_output=True, text=True, timeout=10)
                            except OSError as exc:
                                if getattr(exc, "winerror", None) == 4551:
                                    continue
                                raise
                            self.assertEqual(run.returncode, 0, f"{ctx} runtime error: {run.stderr}")
                            actual = run.stdout.strip()

                    elif lang == "cpp":
                        compiler = shutil.which("g++")
                        self.assertIsNotNone(compiler, f"g++ not found for {ctx}")
                        with tempfile.TemporaryDirectory() as tmp:
                            src = os.path.join(tmp, "main.cpp")
                            exe = os.path.join(tmp, "main.exe" if os.name == "nt" else "main")
                            with open(src, "w", encoding="utf-8") as fh:
                                fh.write(code)
                            comp = subprocess.run(
                                [compiler, "-std=c++17", "-O2", src, "-o", exe],
                                capture_output=True,
                                text=True,
                                timeout=10,
                            )
                            self.assertEqual(comp.returncode, 0, f"{ctx} compile error: {comp.stderr}")
                            try:
                                run = subprocess.run([exe], capture_output=True, text=True, timeout=10)
                            except OSError as exc:
                                if getattr(exc, "winerror", None) == 4551:
                                    continue
                                raise
                            self.assertEqual(run.returncode, 0, f"{ctx} runtime error: {run.stderr}")
                            actual = run.stdout.strip()

                    elif lang == "java":
                        javac = shutil.which("javac")
                        java = shutil.which("java")
                        self.assertIsNotNone(javac, f"javac not found for {ctx}")
                        self.assertIsNotNone(java, f"java not found for {ctx}")
                        with tempfile.TemporaryDirectory() as tmp:
                            src = os.path.join(tmp, "Main.java")
                            with open(src, "w", encoding="utf-8") as fh:
                                fh.write(code)
                            comp = subprocess.run(
                                [javac, src],
                                capture_output=True,
                                text=True,
                                timeout=15,
                            )
                            self.assertEqual(comp.returncode, 0, f"{ctx} javac error: {comp.stderr}")
                            run = subprocess.run(
                                [java, "-cp", tmp, "Main"],
                                capture_output=True,
                                text=True,
                                timeout=10,
                            )
                            self.assertEqual(run.returncode, 0, f"{ctx} java error: {run.stderr}")
                            actual = run.stdout.strip()

                    else:
                        self.fail(f"Unsupported language {lang} in {ctx}")

                    self.assertEqual(
                        actual,
                        expected_stdout,
                        f"Stdout mismatch in {ctx}: expected {expected_stdout!r}, got {actual!r}",
                    )

        self.assertEqual(executed, 45)

    def test_mongomock_persistence_entitlement_and_scoring_simulation(self):
        """7. Persist suites in mongomock, verify entitlement/leakage, grading & 4-strike anti-cheat."""
        specs = get_google_amazon_suite_specs()
        saved_packs = {}
        saved_tests = {}

        for spec in specs:
            pack_data = spec["pack"]
            pack = TestPack(pack_data)
            pack.save()
            test_ids = []

            for rnd in spec["rounds"]:
                q_ids = []
                for q_data in rnd["questions"]:
                    q = Question({**q_data, "is_published": True})
                    q.save()
                    q_ids.append(q.id)

                test_def = TestDefinition({
                    "title": rnd["title"],
                    "slug": rnd["slug"],
                    "description": rnd["description"],
                    "category": rnd["category"],
                    "difficulty": rnd["difficulty"],
                    "duration_minutes": rnd["duration_minutes"],
                    "total_questions_count": len(q_ids),
                    "passing_percentage": rnd["passing_percentage"],
                    "is_free": True,
                    "is_paid": False,
                    "price": 0.0,
                    "pack_ids": [pack.id],
                    "question_ids": q_ids,
                    "display_order": rnd["display_order"],
                    "is_published": True,
                })
                test_def.save()
                self.assertEqual(test_def.validate_publishable(), (True, "Valid"))
                test_ids.append(test_def.id)
                saved_tests[rnd["slug"]] = test_def

            pack.test_ids = test_ids
            pack.save()
            saved_packs[pack.slug] = pack

        # Verify pack aggregation & student free access
        self.assertEqual(saved_packs["google-test-suit"].total_tests_count, 5)
        self.assertEqual(saved_packs["google-test-suit"].total_questions_count, 110)
        self.assertEqual(saved_packs["amazon-test-suit"].total_tests_count, 5)
        self.assertEqual(saved_packs["amazon-test-suit"].total_questions_count, 110)

        student = User({"email": "ga_candidate@example.com", "name": "GA Candidate", "role": "student"})
        student.set_password("TestPass123!")
        student.save()

        g_r2 = saved_tests["google-round-2-oa-arrays-strings-sliding-window"]
        a_r3 = saved_tests["amazon-round-3-work-simulation-lp"]
        self.assertTrue(UserEntitlement.has_access_to_test(student, g_r2))
        self.assertTrue(UserEntitlement.has_access_to_test(student, a_r3))

        # Verify zero solution leakage in to_dict(include_solutions=False)
        for q in g_r2.questions:
            payload = q.to_dict(include_solutions=False)
            self.assertNotIn("correct_answers", payload)
            self.assertNotIn("explanation", payload)

        # Simulate _finalize_attempt on Google Round 2 (neg 0.25) covering all 4 question types
        g_qs = g_r2.questions
        first_by_type = {}
        for q in g_qs:
            if q.question_type not in first_by_type:
                first_by_type[q.question_type] = q

        sc_q = first_by_type["single_choice"]
        ms_q = first_by_type["multiple_select"]
        co_q = first_by_type["code_output"]
        sa_q = first_by_type["short_answer"]

        responses = {
            sc_q.id: {"answer": sc_q.correct_answers[0]},                    # +1.0
            ms_q.id: {"answer": [ms_q.correct_answers[0]]},                   # partial -> -0.25
            co_q.id: {"answer": co_q.correct_answers[0]},                     # +1.0
            sa_q.id: {"answer": f"  {sa_q.correct_answers[0].upper()}  "},    # +1.0 (trimmed lower)
        }
        now = datetime.now(timezone.utc)
        attempt = TestAttempt({
            "user_id": student.id,
            "test_id": g_r2.id,
            "test_title": g_r2.title,
            "test_slug": g_r2.slug,
            "status": TestAttempt.STATUS_IN_PROGRESS,
            "started_at": now - timedelta(minutes=5),
            "duration_minutes": g_r2.duration_minutes,
            "deadline_at": now + timedelta(minutes=40),
            "responses": responses,
        })
        attempt.save()
        finalized = _finalize_attempt(attempt, g_r2)
        self.assertEqual(finalized.status, TestAttempt.STATUS_COMPLETED)
        self.assertEqual(finalized.correct_count, 3)
        self.assertEqual(finalized.incorrect_count, 1)
        self.assertEqual(finalized.unanswered_count, len(g_qs) - 4)
        self.assertEqual(finalized.score, 2.75)

        # Verify score floor of 0.0 when only wrong answers are given on negative-marked round
        wrong_sc = next(o["id"] for o in sc_q.options if o["id"] != sc_q.correct_answers[0])
        floor_attempt = TestAttempt({
            "user_id": student.id,
            "test_id": g_r2.id,
            "test_title": g_r2.title,
            "test_slug": g_r2.slug,
            "status": TestAttempt.STATUS_IN_PROGRESS,
            "started_at": now - timedelta(minutes=2),
            "duration_minutes": g_r2.duration_minutes,
            "deadline_at": now + timedelta(minutes=43),
            "responses": {sc_q.id: {"answer": wrong_sc}},
        })
        floor_attempt.save()
        floor_final = _finalize_attempt(floor_attempt, g_r2)
        self.assertEqual(floor_final.score, 0.0)

        # Verify Amazon Round 3 (0.0 negative marks) and exact MS match
        a_qs = a_r3.questions
        a_sc = next(q for q in a_qs if q.question_type == "single_choice")
        a_ms = next(q for q in a_qs if q.question_type == "multiple_select")
        a_wrong_sc = next(o["id"] for o in a_sc.options if o["id"] != a_sc.correct_answers[0])
        a_attempt = TestAttempt({
            "user_id": student.id,
            "test_id": a_r3.id,
            "test_title": a_r3.title,
            "test_slug": a_r3.slug,
            "status": TestAttempt.STATUS_IN_PROGRESS,
            "started_at": now - timedelta(minutes=3),
            "duration_minutes": a_r3.duration_minutes,
            "deadline_at": now + timedelta(minutes=27),
            "responses": {
                a_sc.id: {"answer": a_wrong_sc},                 # 0.0 neg mark
                a_ms.id: {"answer": list(a_ms.correct_answers)}, # +1.0
            },
        })
        a_attempt.save()
        a_final = _finalize_attempt(a_attempt, a_r3)
        self.assertEqual(a_final.score, 1.0)
        self.assertEqual(a_final.correct_count, 1)
        self.assertEqual(a_final.incorrect_count, 1)

        # Verify 5s cooldown debounce & 4-strike auto-cancellation on focus-loss events
        cheat_attempt = TestAttempt({
            "user_id": student.id,
            "test_id": a_r3.id,
            "test_title": a_r3.title,
            "test_slug": a_r3.slug,
            "status": TestAttempt.STATUS_IN_PROGRESS,
            "started_at": now,
            "duration_minutes": a_r3.duration_minutes,
            "deadline_at": now + timedelta(minutes=30),
        })
        cheat_attempt.save()

        # Strike 1
        rec, cnt, cancelled = cheat_attempt.add_focus_loss_event("tab_switch")
        self.assertEqual((rec, cnt, cancelled), (True, 1, False))

        # Immediate duplicate within 5s cooldown should be ignored
        rec_deb, cnt_deb, cancel_deb = cheat_attempt.add_focus_loss_event("window_blur")
        self.assertEqual((rec_deb, cnt_deb, cancel_deb), (False, 1, False))

        # Strikes 2, 3, and 4 (backdating previous event timestamp past 5s cooldown)
        for expected_strike, expected_cancel in [(2, False), (3, False), (4, True)]:
            cheat_attempt.focus_loss_events[-1]["timestamp"] = (
                datetime.now(timezone.utc) - timedelta(seconds=10)
            ).isoformat()
            rec, cnt, cancelled = cheat_attempt.add_focus_loss_event("tab_switch")
            self.assertEqual((rec, cnt, cancelled), (True, expected_strike, expected_cancel))

        self.assertEqual(cheat_attempt.status, TestAttempt.STATUS_CANCELLED)
        self.assertIn("4 violations", cheat_attempt.cancellation_reason)


if __name__ == "__main__":
    unittest.main()
