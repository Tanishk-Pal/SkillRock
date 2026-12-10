import io
import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

os.environ["TESTING"] = "1"
os.environ["MONGODB_URI"] = ""

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import docx
from app import app
from models.mongo import get_db, User
from models.academic_assessment import (
    AcademicSubject,
    CollegeAssessment,
    CollegeAssessmentAttempt,
)
from services.question_importer import (
    generate_sample_excel_bytes,
    parse_excel_or_csv,
    parse_docx_questions,
    parse_structured_text_questions,
    extract_questions_from_gemini_link,
)


class QuestionImporterAndPoolTestCase(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
        self.client = app.test_client()
        self.db = get_db()
        for col in [
            "users",
            "academic_subjects",
            "college_assessments",
            "college_assessment_attempts",
        ]:
            self.db[col].delete_many({})

        self.teacher = User({
            "name": "Prof. Sharma",
            "email": "teacher@skillrock.test",
            "role": "teacher",
            "is_teacher": True,
            "is_verified": True,
        }).save()

        self.student1 = User({
            "name": "Student One",
            "email": "student1@skillrock.test",
            "role": "student",
            "is_verified": True,
            "hod_approval_status": "approved",
            "semester": 3,
            "academic_year": "2026",
            "enrollment": "EN001",
        }).save()

        self.student2 = User({
            "name": "Student Two",
            "email": "student2@skillrock.test",
            "role": "student",
            "is_verified": True,
            "hod_approval_status": "approved",
            "semester": 3,
            "academic_year": "2026",
            "enrollment": "EN002",
        }).save()

        self.subject = AcademicSubject({
            "name": "Data Structures",
            "code": "CS301",
            "department": "CSE",
            "semester": 3,
        }).save()

    def _login_as(self, user_obj):
        with self.client.session_transaction() as sess:
            sess["_user_id"] = str(user_obj.id)
            sess["_fresh"] = True

    def test_excel_template_and_csv_parsing(self):
        xlsx_bytes = generate_sample_excel_bytes()
        qs = parse_excel_or_csv(xlsx_bytes, "sample.xlsx")
        self.assertGreaterEqual(len(qs), 2)
        self.assertEqual(qs[0]["question_type"], "mcq")
        self.assertGreaterEqual(len(qs[0]["options"]), 4)
        self.assertTrue(qs[0]["correct_answers"])

        csv_text = (
            "Question,Option A,Option B,Option C,Option D,Correct Answer,Marks\n"
            "What is 2+2?,1,2,4,5,C,2\n"
            "Explain recursion.,,,,,Recursion is a function calling itself.,5\n"
        )
        csv_qs = parse_excel_or_csv(csv_text.encode("utf-8"), "quiz.csv")
        self.assertEqual(len(csv_qs), 2)
        self.assertEqual(csv_qs[0]["correct_answers"], ["opt_3"])
        self.assertEqual(csv_qs[0]["marks"], 2.0)
        self.assertEqual(csv_qs[1]["question_type"], "paragraph")

    def test_docx_parsing(self):
        doc = docx.Document()
        doc.add_paragraph("1. Which data structure uses FIFO?")
        doc.add_paragraph("A) Stack")
        doc.add_paragraph("B) Queue")
        doc.add_paragraph("C) Tree")
        doc.add_paragraph("D) Graph")
        doc.add_paragraph("Answer: B")
        doc.add_paragraph("2. Which complexity is binary search?")
        doc.add_paragraph("A) O(n)")
        doc.add_paragraph("B) O(log n)")
        doc.add_paragraph("C) O(n^2)")
        doc.add_paragraph("D) O(1)")
        doc.add_paragraph("Answer: B")
        buf = io.BytesIO()
        doc.save(buf)

        qs = parse_docx_questions(buf.getvalue())
        self.assertEqual(len(qs), 2)
        self.assertEqual(qs[0]["correct_answers"], ["opt_2"])
        self.assertEqual(qs[1]["correct_answers"], ["opt_2"])

    def test_gemini_share_link_extraction_with_mock(self):
        sample_html = """
        <html><body><main>
        1. What does HTTP stand for?
        A) HyperText Transfer Protocol
        B) High Text Transfer Process
        C) Hyperlink Transmission Protocol
        D) Home Tool Transfer Protocol
        Answer: A

        2. Which port does HTTPS use by default?
        A) 21
        B) 80
        C) 443
        D) 8080
        Answer: C
        </main></body></html>
        """
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = sample_html
        with patch("services.question_importer.requests.get", return_value=mock_resp):
            res = extract_questions_from_gemini_link("https://gemini.google.com/share/abc123")
        self.assertTrue(res["success"])
        self.assertEqual(len(res["questions"]), 2)
        self.assertEqual(res["questions"][0]["correct_answers"], ["opt_1"])
        self.assertEqual(res["questions"][1]["correct_answers"], ["opt_3"])

        bad_res = extract_questions_from_gemini_link("https://example.com/not-gemini")
        self.assertFalse(bad_res["success"])

    def test_vertical_excel_and_multiline_cell_formats(self):
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        # Replicate teacher vertical layout from user's screenshot + stray '=' cell
        ws.append(["Q1)", "What is string in C++?"])
        ws.append(["", "Option 1) Datatype"])
        ws.append(["", "Option 2) Character"])
        ws.append(["", "Option 3) Quiz"])
        ws.append(["", "Option 4) Header"])
        ws.append(["", "Answer: Option 1"])
        ws.append(["", "", "", "", "="])
        # Second question in single multi-line cell
        ws.append(["2. Which keyword exits a loop in Python?\nA) stop\nB) break\nC) exit\nD) return\nAnswer: B"])
        buf = io.BytesIO()
        wb.save(buf)

        qs = parse_excel_or_csv(buf.getvalue(), "teacher_custom.xlsx")
        self.assertEqual(len(qs), 2)
        self.assertEqual(qs[0]["question_text"], "What is string in C++?")
        self.assertEqual([o["text"] for o in qs[0]["options"]], ["Datatype", "Character", "Quiz", "Header"])
        self.assertEqual(qs[0]["correct_answers"], ["opt_1"])
        self.assertEqual(qs[1]["question_text"], "Which keyword exits a loop in Python?")
        self.assertEqual(qs[1]["correct_answers"], ["opt_2"])

    def test_gemini_noise_filtering_and_private_app_url(self):
        # Private /app/ URL should cleanly guide to public /share/ or paste fallback
        priv = extract_questions_from_gemini_link("https://gemini.google.com/app/e50dc13ffbe883a3")
        self.assertFalse(priv["success"])
        self.assertTrue(priv.get("needs_paste"))

        # HTML containing Google prompt-template noise inside <script> must NOT leak as questions
        noisy_html = """
        <html><body><main>No public turns here</main>
        <script>
        var boot = "1. Identify the latest state of the Topic: Look through the topic context to identify it\\u0027s latest state.\\n2. Greeting: Based on bullet 1 above\\n- Thoughtful check-in\\n- Progress celebration";
        </script>
        <script>
        AF_initDataCallback({key: 'ds:0', data: ["1. What is the output of print(2 ** 3)?\\nA) 6\\nB) 8\\nC) 9\\nD) 5\\nAnswer: B"]});
        </script>
        </body></html>
        """
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.url = "https://gemini.google.com/share/test123"
        mock_resp.text = noisy_html
        with patch("services.question_importer.requests.get", return_value=mock_resp):
            res = extract_questions_from_gemini_link("https://gemini.google.com/share/test123")
        self.assertTrue(res["success"])
        self.assertEqual(len(res["questions"]), 1)
        self.assertEqual(res["questions"][0]["question_text"], "What is the output of print(2 ** 3)?")
        self.assertEqual(res["questions"][0]["correct_answers"], ["opt_2"])

    def test_teacher_import_endpoints(self):
        self._login_as(self.teacher)
        tpl_resp = self.client.get("/teacher/questions/import-template")
        self.assertEqual(tpl_resp.status_code, 200)
        self.assertIn("spreadsheetml", tpl_resp.content_type)

        xlsx_bytes = generate_sample_excel_bytes()
        imp_resp = self.client.post(
            "/teacher/questions/import",
            data={"file": (io.BytesIO(xlsx_bytes), "bank.xlsx")},
            content_type="multipart/form-data",
        )
        self.assertEqual(imp_resp.status_code, 200)
        payload = imp_resp.get_json()
        self.assertTrue(payload["success"])
        self.assertGreaterEqual(payload["count"], 2)

        raw_resp = self.client.post(
            "/teacher/questions/import",
            json={
                "raw_text": "1. Capital of India?\nA) Mumbai\nB) New Delhi\nC) Pune\nD) Kolkata\nAnswer: B"
            },
        )
        self.assertEqual(raw_resp.status_code, 200)
        self.assertEqual(raw_resp.get_json()["count"], 1)

    def test_100_question_pool_serves_20_random_questions_per_student(self):
        pool_questions = []
        for idx in range(1, 101):
            pool_questions.append({
                "id": f"q_{idx}",
                "question_type": "mcq",
                "question_text": f"Pool Question #{idx}",
                "marks": 1.0,
                "options": [
                    {"id": "a", "text": f"Opt A {idx}"},
                    {"id": "b", "text": f"Opt B {idx}"},
                    {"id": "c", "text": f"Opt C {idx}"},
                    {"id": "d", "text": f"Opt D {idx}"},
                ],
                "correct_answers": ["a"],
            })

        now = datetime.now(timezone.utc)
        assessment = CollegeAssessment({
            "title": "100-Pool Unit Test",
            "slug": "pool-unit-test",
            "subject_id": str(self.subject.id),
            "subject_name": self.subject.name,
            "subject_code": self.subject.code,
            "academic_year": "2026",
            "semester": 3,
            "department": "CSE",
            "teacher_id": str(self.teacher.id),
            "teacher_name": self.teacher.name,
            "duration_minutes": 30,
            "total_marks": 20.0,
            "passing_marks": 8.0,
            "start_datetime": now - timedelta(minutes=10),
            "end_datetime": now + timedelta(hours=2),
            "questions_per_student": 20,
            "questions_data": pool_questions,
            "status": CollegeAssessment.STATUS_PUBLISHED,
        }).save()

        # Student 1 starts test -> receives 20 questions
        self._login_as(self.student1)
        r1 = self.client.post(
            f"/teacher/exam/{assessment.slug}",
            data={
                "student_name": "Student One",
                "enrollment_no": "EN001",
                "student_email": "student1@skillrock.test",
            },
        )
        self.assertEqual(r1.status_code, 200)

        a1 = CollegeAssessmentAttempt.get_active_attempt(str(self.student1.id), str(assessment.id))
        self.assertIsNotNone(a1)
        self.assertEqual(len(a1.assigned_question_ids), 20)
        self.assertEqual(len(a1.resolve_questions(assessment)), 20)

        # Refreshing Student 1 keeps the exact same 20 questions
        r1_reload = self.client.get(f"/teacher/exam/{assessment.slug}")
        self.assertEqual(r1_reload.status_code, 200)
        a1_reloaded = CollegeAssessmentAttempt.get_active_attempt(str(self.student1.id), str(assessment.id))
        self.assertEqual(a1_reloaded.assigned_question_ids, a1.assigned_question_ids)

        # Student 2 starts test -> receives 20 questions, randomized separately
        self._login_as(self.student2)
        r2 = self.client.post(
            f"/teacher/exam/{assessment.slug}",
            data={
                "student_name": "Student Two",
                "enrollment_no": "EN002",
                "student_email": "student2@skillrock.test",
            },
        )
        self.assertEqual(r2.status_code, 200)
        a2 = CollegeAssessmentAttempt.get_active_attempt(str(self.student2.id), str(assessment.id))
        self.assertEqual(len(a2.assigned_question_ids), 20)
        self.assertNotEqual(a1.assigned_question_ids, a2.assigned_question_ids)

        # Submit Student 1 with all 20 assigned questions answered correctly -> max_score must be 20.0
        self._login_as(self.student1)
        a1.responses = {qid: {"answer": "a"} for qid in a1.assigned_question_ids}
        a1.save()
        sub_resp = self.client.post(f"/teacher/exam/{a1.id}/submit")
        self.assertIn(sub_resp.status_code, (200, 302))

        graded = CollegeAssessmentAttempt.get_by_id(a1.id)
        self.assertEqual(graded.max_score, 20.0)
        self.assertEqual(graded.score, 20.0)


if __name__ == "__main__":
    unittest.main()
