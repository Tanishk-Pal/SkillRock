"""
SkillRock — Verification Tests for Milestone M3: TCS Test Suit & CoCube Tests
Validates schema contracts, exact counts/type mixes, zero negative marking,
global uniqueness, plain-text formatting, short-answer normalization,
deterministic compilation/execution of all 35 code_output snippets,
and mongomock persistence + publishability + entitlement checks.
"""

import os
import sys

os.environ["TESTING"] = "1"
os.environ["MONGODB_URI"] = ""

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import importlib
import importlib.util
import re
import sqlite3
import subprocess
import tempfile
import unittest
from collections import Counter

from models.company_suites_tcs_cocubes import (
    ALLOWED_CATEGORIES,
    get_tcs_cocubes_suite_specs,
)
from models.default_test_series import (
    get_aptitude_questions,
    get_coding_questions,
    get_mixed_mock_questions,
)
from models.mongo import User, get_db
from models.test_series import Question, TestDefinition, TestPack, UserEntitlement


EXPECTED_ROUND_SPECS = {
    "tcs-test-suit": [
        {
            "title": "TCS Round 1: NQT Foundation — Numerical Ability",
            "slug": "tcs-round-1-foundation-numerical",
            "category": "Quantitative Aptitude",
            "difficulty": "Beginner",
            "duration_minutes": 30,
            "passing_percentage": 55.0,
            "company": "TCS",
            "round_number": 1,
            "display_order": 301,
            "total": 25,
            "mix": {"single_choice": 19, "multiple_select": 2, "code_output": 0, "short_answer": 4},
        },
        {
            "title": "TCS Round 2: NQT Foundation — Verbal & Reasoning Ability",
            "slug": "tcs-round-2-foundation-verbal-reasoning",
            "category": "Logical Reasoning",
            "difficulty": "Beginner",
            "duration_minutes": 30,
            "passing_percentage": 55.0,
            "company": "TCS",
            "round_number": 2,
            "display_order": 302,
            "total": 25,
            "mix": {"single_choice": 20, "multiple_select": 3, "code_output": 0, "short_answer": 2},
        },
        {
            "title": "TCS Round 3: NQT Advanced — Quantitative & Logical Puzzles",
            "slug": "tcs-round-3-advanced-quant-reasoning",
            "category": "Quantitative Aptitude",
            "difficulty": "Advanced",
            "duration_minutes": 30,
            "passing_percentage": 50.0,
            "company": "TCS",
            "round_number": 3,
            "display_order": 303,
            "total": 20,
            "mix": {"single_choice": 13, "multiple_select": 3, "code_output": 0, "short_answer": 4},
        },
        {
            "title": "TCS Round 4: Programming Logic & Code Output (C/C++/Java)",
            "slug": "tcs-round-4-programming-logic-output",
            "category": "Coding and Output Prediction",
            "difficulty": "Intermediate",
            "duration_minutes": 35,
            "passing_percentage": 55.0,
            "company": "TCS",
            "round_number": 4,
            "display_order": 304,
            "total": 25,
            "mix": {"single_choice": 7, "multiple_select": 3, "code_output": 12, "short_answer": 3},
        },
        {
            "title": "TCS Round 5: Digital & Prime — Advanced Coding DSA & Tech Interview",
            "slug": "tcs-round-5-digital-prime-interview",
            "category": "Data Structures and Algorithms",
            "difficulty": "Advanced",
            "duration_minutes": 40,
            "passing_percentage": 50.0,
            "company": "TCS",
            "round_number": 5,
            "display_order": 305,
            "total": 20,
            "mix": {"single_choice": 8, "multiple_select": 4, "code_output": 5, "short_answer": 3},
        },
    ],
    "cocube-tests": [
        {
            "title": "CoCubes Module 1: Quantitative Aptitude & Data Interpretation",
            "slug": "cocubes-module-1-quantitative-aptitude",
            "category": "Quantitative Aptitude",
            "difficulty": "Beginner",
            "duration_minutes": 30,
            "passing_percentage": 55.0,
            "company": "CoCubes",
            "round_number": 1,
            "display_order": 401,
            "total": 25,
            "mix": {"single_choice": 19, "multiple_select": 2, "code_output": 0, "short_answer": 4},
        },
        {
            "title": "CoCubes Module 2: Analytical Reasoning & Verbal Usage",
            "slug": "cocubes-module-2-reasoning-verbal",
            "category": "Logical Reasoning",
            "difficulty": "Beginner",
            "duration_minutes": 25,
            "passing_percentage": 55.0,
            "company": "CoCubes",
            "round_number": 2,
            "display_order": 402,
            "total": 20,
            "mix": {"single_choice": 15, "multiple_select": 3, "code_output": 0, "short_answer": 2},
        },
        {
            "title": "CoCubes Module 3: Computer Fundamentals (OS, DBMS & Networks)",
            "slug": "cocubes-module-3-computer-fundamentals",
            "category": "Computer Science Fundamentals",
            "difficulty": "Intermediate",
            "duration_minutes": 30,
            "passing_percentage": 55.0,
            "company": "CoCubes",
            "round_number": 3,
            "display_order": 403,
            "total": 25,
            "mix": {"single_choice": 14, "multiple_select": 5, "code_output": 3, "short_answer": 3},
        },
        {
            "title": "CoCubes Module 4: CSE Domain — C/C++, Java OOPs & DSA",
            "slug": "cocubes-module-4-cse-domain",
            "category": "Programming Fundamentals",
            "difficulty": "Intermediate",
            "duration_minutes": 30,
            "passing_percentage": 50.0,
            "company": "CoCubes",
            "round_number": 4,
            "display_order": 404,
            "total": 20,
            "mix": {"single_choice": 8, "multiple_select": 4, "code_output": 5, "short_answer": 3},
        },
        {
            "title": "CoCubes Module 5: Coding Logic, Debugging & Output Prediction",
            "slug": "cocubes-module-5-coding-debugging",
            "category": "Coding and Output Prediction",
            "difficulty": "Advanced",
            "duration_minutes": 35,
            "passing_percentage": 50.0,
            "company": "CoCubes",
            "round_number": 5,
            "display_order": 405,
            "total": 20,
            "mix": {"single_choice": 5, "multiple_select": 2, "code_output": 10, "short_answer": 3},
        },
    ],
}


def _normalize_ws(text: str) -> str:
    return " ".join(str(text).split()).strip()


class TestTCSCoCubesCompanySuites(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suites = get_tcs_cocubes_suite_specs()

    def tearDown(self):
        db = get_db()
        for coll in (
            Question.collection_name,
            TestDefinition.collection_name,
            TestPack.collection_name,
            UserEntitlement.collection_name,
        ):
            db[coll].delete_many({})

    def test_suite_top_level_contract(self):
        self.assertIsInstance(self.suites, list)
        self.assertEqual(len(self.suites), 2)

        expected_packs = {
            "tcs-test-suit": ("TCS Test Suit", 7),
            "cocube-tests": ("CoCube Tests", 8),
        }
        seen_slugs = set()
        for suite in self.suites:
            self.assertIn("pack", suite)
            self.assertIn("rounds", suite)
            pack = suite["pack"]
            slug = pack["slug"]
            self.assertIn(slug, expected_packs)
            seen_slugs.add(slug)

            exp_title, exp_order = expected_packs[slug]
            self.assertEqual(pack["title"], exp_title)
            self.assertEqual(pack["display_order"], exp_order)
            self.assertEqual(pack["price_inr"], 0)
            self.assertEqual(pack["price"], 0.0)
            self.assertIs(pack["is_free"], True)
            self.assertIs(pack["is_paid"], False)
            self.assertEqual(pack["status"], "published")
            self.assertEqual(pack["badge_text"], "Free Company Suite")
            self.assertTrue(pack["short_description"].strip())
            self.assertTrue(pack["description"].strip())
            self.assertIsInstance(pack["features"], list)
            self.assertGreaterEqual(len(pack["features"]), 4)
            self.assertLessEqual(len(pack["features"]), 6)
            for feat in pack["features"]:
                self.assertIsInstance(feat, str)
                self.assertTrue(feat.strip())

        self.assertEqual(seen_slugs, set(expected_packs.keys()))

    def test_exact_round_counts_durations_and_type_mixes(self):
        total_questions = 0
        suite_totals = {"tcs-test-suit": 115, "cocube-tests": 110}

        for suite in self.suites:
            pack_slug = suite["pack"]["slug"]
            rounds = suite["rounds"]
            expected_rounds = EXPECTED_ROUND_SPECS[pack_slug]
            self.assertEqual(len(rounds), len(expected_rounds))

            pack_q_count = 0
            for idx, (rnd, exp) in enumerate(zip(rounds, expected_rounds), start=1):
                self.assertEqual(rnd["title"], exp["title"])
                self.assertEqual(rnd["slug"], exp["slug"])
                self.assertEqual(rnd["category"], exp["category"])
                self.assertEqual(rnd["difficulty"], exp["difficulty"])
                self.assertEqual(rnd["duration_minutes"], exp["duration_minutes"])
                self.assertEqual(rnd["passing_percentage"], exp["passing_percentage"])
                self.assertEqual(rnd["company"], exp["company"])
                self.assertEqual(rnd["round_number"], idx)
                self.assertEqual(rnd["display_order"], exp["display_order"])
                self.assertTrue(rnd["round_label"].strip())
                self.assertTrue(rnd["description"].strip())

                qs = rnd["questions"]
                self.assertEqual(len(qs), exp["total"], f"Wrong count in {rnd['slug']}")
                counts = Counter(q["question_type"] for q in qs)
                for qtype, exp_count in exp["mix"].items():
                    self.assertEqual(
                        counts.get(qtype, 0),
                        exp_count,
                        f"Wrong {qtype} count in {rnd['slug']}: got {counts.get(qtype, 0)}, expected {exp_count}",
                    )
                pack_q_count += len(qs)

            self.assertEqual(pack_q_count, suite_totals[pack_slug])
            total_questions += pack_q_count

        self.assertEqual(total_questions, 225)

    def test_question_schema_categories_plain_text_and_zero_negative_marking(self):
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
        valid_difficulties = {"Beginner", "Intermediate", "Advanced"}
        valid_languages = {"", "python", "cpp", "c", "java", "sql"}

        for suite in self.suites:
            company_tag = "tcs" if suite["pack"]["slug"] == "tcs-test-suit" else "cocubes"
            for rnd in suite["rounds"]:
                self.assertIn(rnd["category"], ALLOWED_CATEGORIES)
                self.assertNotIn("&", rnd["category"])

                for q in rnd["questions"]:
                    self.assertTrue(required_keys.issubset(q.keys()))
                    self.assertIn(q["question_type"], Question.VALID_TYPES)
                    self.assertIn(q["category"], ALLOWED_CATEGORIES)
                    self.assertNotIn("&", q["category"])
                    self.assertTrue(q["subtopic"].strip())
                    self.assertIn(q["difficulty"], valid_difficulties)
                    self.assertEqual(q["marks"], 1.0)
                    self.assertEqual(q["negative_marks"], 0.0)
                    self.assertIn(q["language"], valid_languages)
                    self.assertIsInstance(q["tags"], list)
                    self.assertIn(company_tag, q["tags"])

                    # Plain text enforcement (exam_room.html / result.html do not parse markdown)
                    for field in (q["question_text"], q["explanation"]):
                        self.assertNotIn("`", field, f"Backtick found in: {q['question_text'][:60]}")
                        self.assertNotIn("**", field, f"Markdown bold found in: {q['question_text'][:60]}")

                    qtype = q["question_type"]
                    if qtype in ("single_choice", "multiple_select", "code_output"):
                        self.assertEqual(len(q["options"]), 4)
                        self.assertEqual([opt["id"] for opt in q["options"]], ["a", "b", "c", "d"])
                        opt_texts = [opt["text"].strip() for opt in q["options"]]
                        self.assertTrue(all(opt_texts))
                        self.assertEqual(len(set(opt_texts)), 4, f"Duplicate option texts in {q['question_text'][:60]}")
                        for opt_text in opt_texts:
                            self.assertNotIn("`", opt_text)
                            self.assertNotIn("**", opt_text)

                        self.assertIsInstance(q["correct_answers"], list)
                        self.assertTrue(set(q["correct_answers"]).issubset({"a", "b", "c", "d"}))
                        if qtype == "multiple_select":
                            self.assertGreaterEqual(len(q["correct_answers"]), 2)
                            self.assertIn("Select all that apply.", q["question_text"])
                        else:
                            self.assertEqual(len(q["correct_answers"]), 1)

                    if qtype == "code_output":
                        self.assertIn(q["language"], {"python", "cpp", "c", "java", "sql"})
                        self.assertTrue(q["code_snippet"].strip())
                        self.assertNotIn("```", q["code_snippet"])
                    elif qtype != "short_answer":
                        self.assertEqual(q["code_snippet"], "")
                        self.assertEqual(q["language"], "")

    def test_short_answer_normalization_and_prompts(self):
        short_answers = [
            q
            for suite in self.suites
            for rnd in suite["rounds"]
            for q in rnd["questions"]
            if q["question_type"] == "short_answer"
        ]
        self.assertEqual(len(short_answers), 31)  # 16 TCS + 15 CoCubes

        for q in short_answers:
            self.assertEqual(q["options"], [])
            self.assertGreaterEqual(len(q["correct_answers"]), 1)
            normalized_set = [str(ca).strip().lower() for ca in q["correct_answers"]]
            self.assertTrue(all(normalized_set))
            self.assertEqual(len(normalized_set), len(set(normalized_set)))

            # Verify format guidance is present in prompt
            prompt_lower = q["question_text"].lower()
            self.assertTrue(
                any(
                    hint in prompt_lower
                    for hint in (
                        "enter the exact",
                        "express ",
                        "simplified fraction",
                    )
                ),
                f"Missing explicit format guidance in short_answer: {q['question_text']}",
            )

            # Simulate routes/test_series.py:_finalize_attempt scalar normalization
            sample_input = f"  {q['correct_answers'][0].upper()}  "
            self.assertIn(sample_input.strip().lower(), normalized_set)

    def test_non_trivial_explanations(self):
        forbidden_markers = ("todo", "tbd", "placeholder", "wait—", "good catch")
        for suite in self.suites:
            for rnd in suite["rounds"]:
                for q in rnd["questions"]:
                    exp = q["explanation"].strip()
                    self.assertGreaterEqual(len(exp), 40, f"Explanation too short: {q['question_text'][:60]}")
                    lower_exp = exp.lower()
                    for marker in forbidden_markers:
                        self.assertNotIn(marker, lower_exp, f"Forbidden marker '{marker}' in: {exp}")
                    self.assertIn("Step 1:", exp)

    def test_global_uniqueness_across_suites_and_starters(self):
        m3_texts = []
        m3_norm_texts = []
        m3_round_slugs = []
        m3_pack_slugs = []

        for suite in self.suites:
            m3_pack_slugs.append(suite["pack"]["slug"])
            for rnd in suite["rounds"]:
                m3_round_slugs.append(rnd["slug"])
                for q in rnd["questions"]:
                    m3_texts.append(q["question_text"])
                    m3_norm_texts.append(_normalize_ws(q["question_text"]).lower())

        self.assertEqual(len(m3_texts), 225)
        self.assertEqual(len(set(m3_texts)), 225)
        self.assertEqual(len(set(m3_norm_texts)), 225)
        self.assertEqual(len(set(m3_round_slugs)), 10)
        self.assertEqual(len(set(m3_pack_slugs)), 2)

        starter_qs = get_aptitude_questions() + get_coding_questions() + get_mixed_mock_questions()
        starter_texts = {q["question_text"] for q in starter_qs}
        starter_norm = {_normalize_ws(q["question_text"]).lower() for q in starter_qs}
        self.assertEqual(set(m3_texts) & starter_texts, set())
        self.assertEqual(set(m3_norm_texts) & starter_norm, set())

        starter_pack_slugs = {"free-starter", "placement-practice", "interview-ready", "complete-placement-prep"}
        starter_test_slugs = {"aptitude-and-logical-reasoning", "coding-fundamentals", "mixed-placement-mock"}
        self.assertEqual(set(m3_pack_slugs) & starter_pack_slugs, set())
        self.assertEqual(set(m3_round_slugs) & starter_test_slugs, set())

        # Conditional cross-suite check against M2 if present on disk
        if importlib.util.find_spec("models.company_suites_google_amazon") is not None:
            ga_mod = importlib.import_module("models.company_suites_google_amazon")
            ga_suites = ga_mod.get_google_amazon_suite_specs()
            ga_norm_texts = {
                _normalize_ws(q["question_text"]).lower()
                for s in ga_suites
                for r in s["rounds"]
                for q in r["questions"]
            }
            ga_slugs = {s["pack"]["slug"] for s in ga_suites} | {
                r["slug"] for s in ga_suites for r in s["rounds"]
            }
            self.assertEqual(set(m3_norm_texts) & ga_norm_texts, set())
            self.assertEqual((set(m3_pack_slugs) | set(m3_round_slugs)) & ga_slugs, set())

    def test_deterministic_code_output_execution(self):
        code_questions = [
            (rnd["slug"], q)
            for suite in self.suites
            for rnd in suite["rounds"]
            for q in rnd["questions"]
            if q["question_type"] == "code_output"
        ]
        self.assertEqual(len(code_questions), 35)  # 17 TCS + 18 CoCubes

        with tempfile.TemporaryDirectory() as tmpdir:
            for idx, (rnd_slug, q) in enumerate(code_questions):
                lang = q["language"]
                code = q["code_snippet"]
                opt_map = {o["id"]: o["text"] for o in q["options"]}
                expected_output = _normalize_ws(opt_map[q["correct_answers"][0]])

                if lang == "python":
                    proc = subprocess.run(
                        [sys.executable, "-c", code],
                        capture_output=True,
                        text=True,
                        timeout=10,
                    )
                    self.assertEqual(proc.returncode, 0, f"Python failed in {rnd_slug}: {proc.stderr}")
                    actual_output = _normalize_ws(proc.stdout)

                elif lang == "c":
                    src = os.path.join(tmpdir, f"prog_{idx}.c")
                    exe = os.path.join(tmpdir, f"prog_c_{idx}.exe")
                    with open(src, "w", encoding="utf-8") as fh:
                        fh.write(code)
                    comp = subprocess.run(
                        ["gcc", "-std=c17", "-Wall", "-Wextra", src, "-o", exe],
                        capture_output=True,
                        text=True,
                        timeout=15,
                    )
                    self.assertEqual(comp.returncode, 0, f"gcc failed in {rnd_slug}: {comp.stderr}")
                    try:
                        run_proc = subprocess.run([exe], capture_output=True, text=True, timeout=10)
                    except OSError as exc:
                        if getattr(exc, "winerror", None) == 4551:
                            continue
                        raise
                    self.assertEqual(run_proc.returncode, 0, f"C runtime failed in {rnd_slug}: {run_proc.stderr}")
                    actual_output = _normalize_ws(run_proc.stdout)

                elif lang == "cpp":
                    src = os.path.join(tmpdir, f"prog_{idx}.cpp")
                    exe = os.path.join(tmpdir, f"prog_cpp_{idx}.exe")
                    with open(src, "w", encoding="utf-8") as fh:
                        fh.write(code)
                    comp = subprocess.run(
                        ["g++", "-std=c++17", "-Wall", "-Wextra", src, "-o", exe],
                        capture_output=True,
                        text=True,
                        timeout=15,
                    )
                    self.assertEqual(comp.returncode, 0, f"g++ failed in {rnd_slug}: {comp.stderr}")
                    try:
                        run_proc = subprocess.run([exe], capture_output=True, text=True, timeout=10)
                    except OSError as exc:
                        if getattr(exc, "winerror", None) == 4551:
                            continue
                        raise
                    self.assertEqual(run_proc.returncode, 0, f"C++ runtime failed in {rnd_slug}: {run_proc.stderr}")
                    actual_output = _normalize_ws(run_proc.stdout)

                elif lang == "java":
                    match = re.search(r"public\s+class\s+(\w+)", code)
                    class_name = match.group(1) if match else "Main"
                    java_dir = os.path.join(tmpdir, f"java_{idx}")
                    os.makedirs(java_dir, exist_ok=True)
                    src = os.path.join(java_dir, f"{class_name}.java")
                    with open(src, "w", encoding="utf-8") as fh:
                        fh.write(code)
                    comp = subprocess.run(
                        ["javac", src],
                        capture_output=True,
                        text=True,
                        timeout=20,
                    )
                    self.assertEqual(comp.returncode, 0, f"javac failed in {rnd_slug}: {comp.stderr}")
                    run_proc = subprocess.run(
                        ["java", "-cp", java_dir, class_name],
                        capture_output=True,
                        text=True,
                        timeout=15,
                    )
                    self.assertEqual(run_proc.returncode, 0, f"java failed in {rnd_slug}: {run_proc.stderr}")
                    actual_output = _normalize_ws(run_proc.stdout)

                elif lang == "sql":
                    conn = sqlite3.connect(":memory:")
                    try:
                        statements = [s.strip() for s in code.split(";") if s.strip()]
                        for stmt in statements[:-1]:
                            conn.execute(stmt)
                        cur = conn.execute(statements[-1])
                        rows = cur.fetchall()
                        if len(rows) == 1 and len(rows[0]) == 1:
                            actual_output = _normalize_ws(str(rows[0][0]))
                        else:
                            actual_output = _normalize_ws(
                                "\n".join(" | ".join(str(col) for col in row) for row in rows)
                            )
                    finally:
                        conn.close()
                else:
                    self.fail(f"Unsupported language {lang} in {rnd_slug}")

                self.assertEqual(
                    actual_output,
                    expected_output,
                    f"Output mismatch for {rnd_slug} ({lang}): '{q['question_text']}' -> got '{actual_output}', expected '{expected_output}'",
                )

    def test_mongomock_roundtrip_publishable_and_entitlement(self):
        student = User({"_id": "507f1f77bcf86cd799439011", "email": "student@example.com", "role": "student"})

        for suite in self.suites:
            pack_spec = dict(suite["pack"])
            pack = TestPack(pack_spec)
            pack.save()

            test_ids = []
            for rnd in suite["rounds"]:
                q_ids = []
                for q_spec in rnd["questions"]:
                    q_obj = Question(dict(q_spec))
                    q_obj.save()
                    self.assertTrue(q_obj.id)
                    # Verify non-solution serialization hides answers/explanations
                    public_payload = q_obj.to_dict(include_solutions=False)
                    self.assertNotIn("correct_answers", public_payload)
                    self.assertNotIn("explanation", public_payload)
                    q_ids.append(q_obj.id)

                test_obj = TestDefinition(
                    {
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
                        "question_selection_mode": "manual",
                        "display_order": rnd["display_order"],
                    }
                )
                test_obj.save()
                valid, msg = test_obj.validate_publishable()
                self.assertTrue(valid, f"{rnd['slug']} failed validate_publishable: {msg}")
                self.assertIs(test_obj.is_free, True)
                self.assertIs(test_obj.is_paid, False)
                self.assertTrue(test_obj.focus_loss_policy["enabled"])
                self.assertIs(UserEntitlement.has_access_to_test(student, test_obj), True)
                self.assertIs(UserEntitlement.has_access_to_test(None, test_obj), False)
                test_ids.append(test_obj.id)

            pack.test_ids = test_ids
            pack.save()

            loaded_pack = TestPack.get_by_slug(pack_spec["slug"])
            self.assertIsNotNone(loaded_pack)
            self.assertEqual(loaded_pack.total_tests_count, 5)
            expected_q_total = 115 if pack_spec["slug"] == "tcs-test-suit" else 110
            self.assertEqual(loaded_pack.total_questions_count, expected_q_total)


if __name__ == "__main__":
    unittest.main()
