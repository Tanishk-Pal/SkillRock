"""
SkillRock — Smart Question Paper Importer
Fast, low-overhead extraction of MCQ & Paragraph questions from:
1. Excel (.xlsx) and CSV (.csv) files
2. MS Word (.docx) documents (tables + paragraphs)
3. Gemini chat share links & pasted raw text (deterministic regex first, Gemini API fallback)
"""

import csv
import io
import json
import os
import re
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup


_HEADER_ALIASES = {
    "question": "question_text",
    "question text": "question_text",
    "question_text": "question_text",
    "prompt": "question_text",
    "statement": "question_text",
    "q": "question_text",
    "type": "question_type",
    "question type": "question_type",
    "question_type": "question_type",
    "marks": "marks",
    "mark": "marks",
    "points": "marks",
    "score": "marks",
    "topic": "topic",
    "subject": "topic",
    "section": "topic",
    "option a": "opt_a",
    "option_a": "opt_a",
    "option 1": "opt_a",
    "opt_a": "opt_a",
    "opt_1": "opt_a",
    "a": "opt_a",
    "option b": "opt_b",
    "option_b": "opt_b",
    "option 2": "opt_b",
    "opt_b": "opt_b",
    "opt_2": "opt_b",
    "b": "opt_b",
    "option c": "opt_c",
    "option_c": "opt_c",
    "option 3": "opt_c",
    "opt_c": "opt_c",
    "opt_3": "opt_c",
    "c": "opt_c",
    "option d": "opt_d",
    "option_d": "opt_d",
    "option 4": "opt_d",
    "opt_d": "opt_d",
    "opt_4": "opt_d",
    "d": "opt_d",
    "option e": "opt_e",
    "option_e": "opt_e",
    "opt_e": "opt_e",
    "correct": "correct",
    "correct answer": "correct",
    "correct_answer": "correct",
    "answer": "correct",
    "ans": "correct",
    "key": "correct",
    "explanation": "explanation",
    "solution": "explanation",
    "rubric": "evaluation_rubric",
    "evaluation_rubric": "evaluation_rubric",
    "model answer": "evaluation_rubric",
    "model_answer": "evaluation_rubric",
}


def _clean_cell(val):
    if val is None:
        return ""
    return str(val).strip()


def _parse_marks(val, default=1.0):
    try:
        m = float(str(val).strip())
        return m if m > 0 else default
    except (ValueError, TypeError):
        return default


def _resolve_correct_option_id(correct_raw, options):
    """Maps 'A', 'B', '2', 'opt_2', 'Option B', or exact option text to an option ID."""
    if not options:
        return []
    raw = str(correct_raw or "").strip()
    if not raw:
        return [options[0]["id"]]

    low = raw.lower()
    # Direct option ID match (opt_1, opt_2...)
    for opt in options:
        if low == opt["id"].lower():
            return [opt["id"]]

    # Letter code: A, B, C, D, E or Option A / (A) / A)
    m = re.match(r"^(?:option\s*)?\(?([a-f])\)?[.):\-]?$", low)
    if m:
        idx = ord(m.group(1)) - ord("a")
        if 0 <= idx < len(options):
            return [options[idx]["id"]]

    # Leading letter like "B) Python list" or "C. O(log n)"
    m_lead = re.match(r"^\(?([a-f])\)?[.):\-]\s+", low)
    if m_lead:
        idx = ord(m_lead.group(1)) - ord("a")
        if 0 <= idx < len(options):
            return [options[idx]["id"]]

    # Numeric index: 1, 2, 3, 4
    if low.isdigit():
        idx = int(low) - 1
        if 0 <= idx < len(options):
            return [options[idx]["id"]]

    # Exact or substring text match
    for opt in options:
        if opt["text"].strip().lower() == low:
            return [opt["id"]]
    for opt in options:
        if low in opt["text"].strip().lower():
            return [opt["id"]]

    return [options[0]["id"]]


def _normalize_question(raw_dict):
    q_text = _clean_cell(raw_dict.get("question_text"))
    if not q_text:
        return None

    marks = _parse_marks(raw_dict.get("marks"), 1.0)
    topic = _clean_cell(raw_dict.get("topic")) or "General"
    explanation = _clean_cell(raw_dict.get("explanation"))
    rubric = _clean_cell(raw_dict.get("evaluation_rubric"))

    # Collect options from either pre-built list or opt_a..opt_e columns
    options = []
    if isinstance(raw_dict.get("options"), list):
        for i, item in enumerate(raw_dict["options"]):
            txt = _clean_cell(item.get("text") if isinstance(item, dict) else item)
            if txt:
                options.append({"id": f"opt_{len(options) + 1}", "text": txt})
    else:
        for key in ("opt_a", "opt_b", "opt_c", "opt_d", "opt_e"):
            txt = _clean_cell(raw_dict.get(key))
            if txt:
                options.append({"id": f"opt_{len(options) + 1}", "text": txt})

    q_type_raw = _clean_cell(raw_dict.get("question_type")).lower()
    if q_type_raw in ("paragraph", "subjective", "short_answer", "long_answer", "descriptive", "essay"):
        q_type = "paragraph"
    elif q_type_raw in ("mcq", "multiple_choice", "choice", "single_choice", "true_false"):
        q_type = "mcq" if len(options) >= 2 else "paragraph"
    else:
        q_type = "mcq" if len(options) >= 2 else "paragraph"

    if q_type == "mcq":
        correct_raw = raw_dict.get("correct")
        if not correct_raw and isinstance(raw_dict.get("correct_answers"), list) and raw_dict["correct_answers"]:
            correct_raw = raw_dict["correct_answers"][0]
        correct_ids = _resolve_correct_option_id(correct_raw, options)
        return {
            "question_type": "mcq",
            "question_text": q_text,
            "marks": marks,
            "topic": topic,
            "options": options,
            "correct_answers": correct_ids,
            "explanation": explanation,
            "evaluation_rubric": "",
        }

    # Paragraph question
    if not rubric and raw_dict.get("correct"):
        rubric = _clean_cell(raw_dict.get("correct"))
    return {
        "question_type": "paragraph",
        "question_text": q_text,
        "marks": marks,
        "topic": topic,
        "options": [],
        "correct_answers": [],
        "explanation": explanation,
        "evaluation_rubric": rubric,
    }


def _rows_to_questions(rows_iter):
    """Maps tabular rows (with a header row) into normalized question dictionaries."""
    rows = list(rows_iter)
    if not rows:
        return []

    # Find first non-empty row as header
    header_idx = 0
    col_map = {}
    for idx, row in enumerate(rows[:10]):
        mapped = {}
        for c_i, cell in enumerate(row):
            norm_h = re.sub(r"\s+", " ", _clean_cell(cell).lower().replace("_", " "))
            norm_h = re.sub(r"[^a-z0-9 ]", "", norm_h).strip()
            if norm_h in _HEADER_ALIASES:
                mapped[c_i] = _HEADER_ALIASES[norm_h]
        if "question_text" in mapped.values():
            header_idx = idx
            col_map = mapped
            break

    # Fallback positional layout: Question | Option A | Option B | Option C | Option D | Correct | Marks
    if not col_map:
        first = rows[0]
        if len(first) >= 5:
            col_map = {0: "question_text", 1: "opt_a", 2: "opt_b", 3: "opt_c", 4: "opt_d"}
            if len(first) >= 6:
                col_map[5] = "correct"
            if len(first) >= 7:
                col_map[6] = "marks"
            header_idx = -1  # Include first row as data
        else:
            return []

    questions = []
    for row in rows[header_idx + 1:]:
        raw = {}
        for c_i, field in col_map.items():
            if c_i < len(row):
                raw[field] = row[c_i]
        norm = _normalize_question(raw)
        if norm:
            questions.append(norm)
    return questions


def parse_excel_or_csv(file_bytes, filename=""):
    """Parses .xlsx or .csv into normalized question dicts."""
    ext = os.path.splitext(filename.lower())[1]
    if ext == ".csv":
        text = file_bytes.decode("utf-8-sig", errors="replace")
        reader = csv.reader(io.StringIO(text))
        return _rows_to_questions(reader)

    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
    try:
        ws = wb.active
        return _rows_to_questions(ws.iter_rows(values_only=True))
    finally:
        wb.close()


def generate_sample_excel_bytes():
    """Creates a clean downloadable .xlsx template for teachers."""
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Questions"
    ws.append(["Question", "Type", "Option A", "Option B", "Option C", "Option D", "Correct Answer", "Marks", "Topic", "Explanation"])
    ws.append(["Which keyword defines a function in Python?", "mcq", "func", "def", "function", "lambda", "B", 1, "Python Basics", "Python uses def to define functions."])
    ws.append(["What is the time complexity of binary search?", "mcq", "O(n)", "O(n log n)", "O(log n)", "O(1)", "C", 2, "Algorithms", "Binary search halves the search space each step."])
    ws.append(["Explain the difference between a list and a tuple in Python.", "paragraph", "", "", "", "", "Lists are mutable; tuples are immutable.", 5, "Data Structures", ""])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def parse_structured_text_questions(raw_text):
    """
    Fast deterministic parser for numbered/formatted MCQs and Paragraph questions
    commonly output by Word documents, Gemini, or plain text sheets.
    """
    if not raw_text or not raw_text.strip():
        return []

    lines = [re.sub(r"[*_`]+", "", ln).strip() for ln in raw_text.splitlines()]
    questions = []
    cur = None

    q_start_re = re.compile(r"^(?:Q(?:uestion)?\s*)?(\d{1,3})\s*[).:\-]\s+(.+)$", re.IGNORECASE)
    opt_re = re.compile(r"^(?:[-*•]\s*)?\(?([A-Ea-e])\)\s*(.+)$|^([A-Ea-e])[.)]\s+(.+)$")
    ans_re = re.compile(r"^(?:Correct\s+Answer|Answer|Ans)\s*[:\-]\s*(.+)$", re.IGNORECASE)
    exp_re = re.compile(r"^(?:Explanation|Solution|Hint|Rubric)\s*[:\-]\s*(.+)$", re.IGNORECASE)
    marks_re = re.compile(r"\((\d+(?:\.\d+)?)\s*(?:marks?|pts?|points?)\)\s*$", re.IGNORECASE)

    def _flush():
        nonlocal cur
        if cur and cur.get("question_text"):
            norm = _normalize_question(cur)
            if norm:
                questions.append(norm)
        cur = None

    for line in lines:
        if not line:
            continue

        m_q = q_start_re.match(line)
        if m_q:
            # Avoid treating option lines like "a. ..." as questions
            q_body = m_q.group(2).strip()
            marks_val = 1.0
            m_mk = marks_re.search(q_body)
            if m_mk:
                marks_val = _parse_marks(m_mk.group(1), 1.0)
                q_body = q_body[:m_mk.start()].strip()
            _flush()
            cur = {
                "question_text": q_body,
                "options": [],
                "correct": "",
                "explanation": "",
                "evaluation_rubric": "",
                "marks": marks_val,
            }
            continue

        if cur is None:
            continue

        m_opt = opt_re.match(line)
        if m_opt:
            opt_text = (m_opt.group(2) or m_opt.group(4) or "").strip()
            if opt_text:
                cur["options"].append(opt_text)
            continue

        m_ans = ans_re.match(line)
        if m_ans:
            cur["correct"] = m_ans.group(1).strip()
            continue

        m_exp = exp_re.match(line)
        if m_exp:
            cur["explanation"] = m_exp.group(1).strip()
            continue

        # Multi-line continuation on question prompt before options start
        if not cur["options"] and not cur["correct"]:
            cur["question_text"] = (cur["question_text"] + " " + line).strip()

    _flush()
    return questions


def parse_docx_questions(file_bytes):
    """Extracts questions from MS Word (.docx) tables and paragraphs."""
    import docx

    document = docx.Document(io.BytesIO(file_bytes))
    extracted = []

    # 1. Check structured tables in the Word doc first
    for table in document.tables:
        table_rows = [[cell.text.strip() for cell in row.cells] for row in table.rows]
        extracted.extend(_rows_to_questions(table_rows))

    # 2. Extract numbered questions from document paragraphs
    para_text = "\n".join(p.text for p in document.paragraphs if p.text and p.text.strip())
    extracted.extend(parse_structured_text_questions(para_text))

    if extracted:
        return extracted

    # 3. AI fallback if paragraphs have unstructured prose questions
    if para_text.strip():
        return extract_questions_with_gemini(para_text)
    return []


def extract_questions_with_gemini(raw_text):
    """
    Uses Google Gemini API (google-genai) as a structured fallback to extract
    MCQs & Paragraph questions when raw pasted text / Word / share text isn't strictly formatted.
    """
    text_clean = (raw_text or "").strip()
    if not text_clean:
        return []

    # Fast deterministic pass first (0 API cost if structured)
    structured = parse_structured_text_questions(text_clean)
    if structured:
        return structured

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return []

    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        prompt = (
            "Extract all exam questions from the text below and return ONLY a valid JSON array. "
            "Each item must have keys: "
            '"question_type" ("mcq" or "paragraph"), '
            '"question_text" (string), '
            '"options" (array of strings for mcq, empty array [] for paragraph), '
            '"correct" (single option letter "A"/"B"/"C"/"D" or exact answer string), '
            '"marks" (number, default 1), '
            '"topic" (short string), '
            '"explanation" (string).\n\n'
            f"TEXT:\n{text_clean[:50000]}"
        )
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        raw_json = (getattr(resp, "text", "") or "").strip()
        items = json.loads(raw_json)
        if not isinstance(items, list):
            return []
        result = []
        for item in items:
            if isinstance(item, dict):
                norm = _normalize_question(item)
                if norm:
                    result.append(norm)
        return result
    except Exception:
        return []


def extract_questions_from_gemini_link(url):
    """
    Fetches a public Gemini chat share link, extracts readable/embedded conversation text,
    and parses questions deterministically first with Gemini API fallback.
    """
    parsed = urlparse((url or "").strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return {"success": False, "needs_paste": False, "error": "Please enter a valid https:// Gemini share link."}

    try:
        resp = requests.get(
            url.strip(),
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=10,
        )
    except Exception as exc:
        return {
            "success": False,
            "needs_paste": True,
            "error": f"Could not reach share link ({exc}). Copy the questions from Gemini and paste them below instead.",
        }

    if resp.status_code != 200 or not resp.text:
        return {
            "success": False,
            "needs_paste": True,
            "error": "Could not load public content from this Gemini link. Copy the questions from Gemini and paste them below.",
        }

    html = resp.text
    soup = BeautifulSoup(html, "html.parser")

    # Collect visible text + large embedded JSON/script payloads that hold shared turns
    chunks = []
    visible_text = soup.get_text("\n", strip=True)
    if visible_text:
        chunks.append(visible_text)

    for script_tag in soup.find_all("script"):
        s_txt = script_tag.string or ""
        if "AF_initDataCallback" in s_txt or len(s_txt) > 400:
            # Unescape common JS string escapes to expose question lines cleanly
            cleaned = s_txt.replace("\\n", "\n").replace('\\"', '"').replace("\\u003c", "<").replace("\\u003e", ">")
            chunks.append(cleaned)

    combined = "\n".join(chunks)
    if "accounts.google.com" in resp.url or (len(visible_text) < 250 and "Enable JavaScript" in visible_text and len(combined) < 800):
        return {
            "success": False,
            "needs_paste": True,
            "error": "Google requires browser JavaScript for this share link. Copy the questions from Gemini and paste them into the 'Paste Text / Chat Output' box below.",
        }

    questions = extract_questions_with_gemini(combined)
    if not questions:
        return {
            "success": False,
            "needs_paste": True,
            "error": "No extractable questions were exposed in the share page HTML. Please copy the Gemini chat output and paste it below.",
        }

    return {"success": True, "questions": questions, "count": len(questions)}
