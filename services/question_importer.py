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
    "que": "question_text",
    "ques": "question_text",
    "qno": "question_text",
    "q no": "question_text",
    "question no": "question_text",
    "question number": "question_text",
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
    "option1": "opt_a",
    "opt a": "opt_a",
    "opt 1": "opt_a",
    "opt_a": "opt_a",
    "opt_1": "opt_a",
    "a": "opt_a",
    "option b": "opt_b",
    "option_b": "opt_b",
    "option 2": "opt_b",
    "option2": "opt_b",
    "opt b": "opt_b",
    "opt 2": "opt_b",
    "opt_b": "opt_b",
    "opt_2": "opt_b",
    "b": "opt_b",
    "option c": "opt_c",
    "option_c": "opt_c",
    "option 3": "opt_c",
    "option3": "opt_c",
    "opt c": "opt_c",
    "opt 3": "opt_c",
    "opt_c": "opt_c",
    "opt_3": "opt_c",
    "c": "opt_c",
    "option d": "opt_d",
    "option_d": "opt_d",
    "option 4": "opt_d",
    "option4": "opt_d",
    "opt d": "opt_d",
    "opt 4": "opt_d",
    "opt_d": "opt_d",
    "opt_4": "opt_d",
    "d": "opt_d",
    "option e": "opt_e",
    "option_e": "opt_e",
    "option 5": "opt_e",
    "option5": "opt_e",
    "opt e": "opt_e",
    "opt 5": "opt_e",
    "opt_e": "opt_e",
    "opt_5": "opt_e",
    "correct": "correct",
    "correct answer": "correct",
    "correct_answer": "correct",
    "correct option": "correct",
    "correct opt": "correct",
    "right answer": "correct",
    "answer key": "correct",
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
    s = str(val).strip()
    if s == "=":
        return ""
    return s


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

    # Numeric option label: Option 1, Opt 2, 1, 2, 3, 4
    m_opt_num = re.match(r"^(?:option|opt)\s*\(?([1-6])\)?[.):\-]?$", low)
    if m_opt_num:
        idx = int(m_opt_num.group(1)) - 1
        if 0 <= idx < len(options):
            return [options[idx]["id"]]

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


def _parse_vertical_excel_rows(rows):
    """
    Converts vertical/block-style Excel rows (e.g. Col A='Q1)', Col B='What is...?',
    next rows 'Option 1) ...', 'Option 2) ...', or multi-line single cells) into text
    and parses them with parse_structured_text_questions().
    """
    lines = []
    for row in rows:
        cells = [_clean_cell(c) for c in row if _clean_cell(c)]
        if not cells:
            continue
        # If a single cell already contains multi-line Q + options, preserve its newlines
        if len(cells) == 1 and "\n" in cells[0]:
            lines.extend(cells[0].splitlines())
            continue
        # Join adjacent cells in the row with a single space (e.g. "Q1)" + "What is string in C++?")
        # Avoid merging "A" + "Option text" into "A Option text" without punctuation
        if len(cells) >= 2 and re.match(r"^(?:[A-Ea-e]|[1-5]|Option\s*[A-Ea-e1-5])$", cells[0], re.IGNORECASE):
            prefix = cells[0]
            if not re.search(r"[).:\-]$", prefix):
                prefix = f"{prefix})"
            lines.append(f"{prefix} {' '.join(cells[1:])}")
        else:
            lines.append(" ".join(cells))
    return parse_structured_text_questions("\n".join(lines), from_excel=True)


def _rows_to_questions(rows_iter):
    """Maps any teacher Excel/CSV layout (horizontal headered, vertical blocks, or positional) into questions."""
    rows = list(rows_iter)
    if not rows:
        return []

    # Pass A: Headered horizontal table
    header_idx = 0
    col_map = {}
    for idx, row in enumerate(rows[:10]):
        mapped = {}
        for c_i, cell in enumerate(row):
            norm_h = re.sub(r"\s+", " ", _clean_cell(cell).lower().replace("_", " "))
            norm_h = re.sub(r"[^a-z0-9 ]", "", norm_h).strip()
            if norm_h in _HEADER_ALIASES:
                mapped[c_i] = _HEADER_ALIASES[norm_h]
        # Require either question_text + at least one option/answer/marks column, or >= 2 mapped columns
        if "question_text" in mapped.values() and len(mapped) >= 2:
            header_idx = idx
            col_map = mapped
            break

    if col_map:
        questions = []
        for row in rows[header_idx + 1:]:
            raw = {}
            for c_i, field in col_map.items():
                if c_i < len(row):
                    raw[field] = row[c_i]
            norm = _normalize_question(raw)
            if norm:
                questions.append(norm)
        if questions:
            return questions

    # Pass B: Vertical / Multi-row block layout (e.g., Q1) + Option 1)..Option 4) rows, or single-cell multiline)
    vertical_qs = _parse_vertical_excel_rows(rows)
    if vertical_qs:
        return vertical_qs

    # Pass C: Fallback positional layout: Question | Option A | Option B | Option C | Option D | Correct | Marks
    first = rows[0]
    non_empty_first = [c for c in first if _clean_cell(c)]
    if len(non_empty_first) >= 5:
        col_map = {0: "question_text", 1: "opt_a", 2: "opt_b", 3: "opt_c", 4: "opt_d"}
        if len(first) >= 6:
            col_map[5] = "correct"
        if len(first) >= 7:
            col_map[6] = "marks"
        questions = []
        for row in rows:
            raw = {}
            for c_i, field in col_map.items():
                if c_i < len(row):
                    raw[field] = row[c_i]
            norm = _normalize_question(raw)
            if norm:
                questions.append(norm)
        return questions

    return []


def parse_excel_or_csv(file_bytes, filename=""):
    """Parses .xlsx or .csv (any sheet, any horizontal or vertical layout) into normalized question dicts."""
    ext = os.path.splitext(filename.lower())[1]
    if ext == ".csv":
        text = file_bytes.decode("utf-8-sig", errors="replace")
        reader = csv.reader(io.StringIO(text))
        return _rows_to_questions(reader)

    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
    try:
        # Try active worksheet first, then fall back to any other worksheet that has questions
        ws_list = [wb.active] + [s for s in wb.worksheets if s is not wb.active]
        for ws in ws_list:
            qs = _rows_to_questions(ws.iter_rows(values_only=True))
            if qs:
                return qs
        return []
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


_NOISE_SUBSTRINGS = (
    "af_initdatacallback",
    "wiz_global_data",
    "identify the latest state",
    "greeting: based on bullet",
    "thoughtful check-in",
    "progress celebration",
    "reflection prompt",
    "callback to a specific detail",
    "invitation to continue",
    "wrb.fr",
    "gstatic.com",
    "accounts.google.com",
)


def _is_noise_text(text):
    low = (text or "").lower()
    if any(tok in low for tok in _NOISE_SUBSTRINGS):
        return True
    # Reject raw JS/JSON escape leaks like \u0027 or function(...)
    if "\\u00" in low or "function(" in low or "window." in low:
        return True
    return False


def _unescape_js_text(raw):
    if not raw:
        return ""
    s = raw.replace("\\r\\n", "\n").replace("\\n", "\n").replace('\\"', '"').replace("\\'", "'")
    s = s.replace("\\u003c", "<").replace("\\u003e", ">").replace("\\u0026", "&").replace("\\u0027", "'")
    s = re.sub(r"<[^>]+>", " ", s)
    return s


def parse_structured_text_questions(raw_text, from_excel=False):
    """
    Fast deterministic parser for numbered/formatted MCQs and Paragraph questions
    commonly output by Word documents, Excel blocks (Q1 / Option 1), Gemini, or plain text sheets.
    """
    if not raw_text or not raw_text.strip():
        return []

    # Strip only markdown bold/italic wrappers (**bold**, __bold__), preserve code operators like 2 ** 3
    def _clean_md_line(ln):
        s = ln.strip()
        s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
        s = re.sub(r"__([^_]+)__", r"\1", s)
        return s.strip()

    lines = [_clean_md_line(ln) for ln in raw_text.splitlines()]
    questions = []
    cur = None

    # Q1) ..., Q.1 ..., Question 1: ..., 1. ..., 1) ...
    q_explicit_re = re.compile(r"^(?:Q(?:uestion)?\s*\.?\s*)(\d{1,3})\s*[).:\-]?\s+(.+)$", re.IGNORECASE)
    q_numbered_re = re.compile(r"^(\d{1,3})\s*[).:\-]\s+(.+)$")
    # Option 1) ..., Option A: ..., Opt 1. ..., A) ..., (a) ..., - A) ...
    opt_word_re = re.compile(r"^(?:[-*•]\s*)?(?:Option|Opt)\s*\(?([A-Ea-e1-5])\)?\s*[).:\-]?\s+(.+)$", re.IGNORECASE)
    opt_alpha_re = re.compile(r"^(?:[-*•]\s*)?\(?([A-Ea-e])\)\s*(.+)$|^([A-Ea-e])[.)]\s+(.+)$")
    opt_num_re = re.compile(r"^(?:[-*•]\s*)?\(?([1-5])\)?[.)]\s+(.+)$")
    ans_re = re.compile(r"^(?:Correct\s+(?:Answer|Option)|Answer|Ans|Key)\s*[:\-]\s*(.+)$", re.IGNORECASE)
    exp_re = re.compile(r"^(?:Explanation|Solution|Hint|Rubric)\s*[:\-]\s*(.+)$", re.IGNORECASE)
    marks_re = re.compile(r"\((\d+(?:\.\d+)?)\s*(?:marks?|pts?|points?)\)\s*$", re.IGNORECASE)
    correct_marker_re = re.compile(r"(?:\s*[\[(](?:correct|ans|right)[\])]|\s*\*+)$", re.IGNORECASE)

    def _flush():
        nonlocal cur
        if cur and cur.get("question_text"):
            q_txt = cur["question_text"].strip()
            if _is_noise_text(q_txt) or any(_is_noise_text(o) for o in cur.get("options", [])):
                cur = None
                return
            has_options = len(cur.get("options", [])) >= 2
            # Guard against non-question numbered bullets (e.g. from Gemini UI/system instructions)
            if not has_options and not cur.get("explicit_q") and not from_excel:
                looks_like_q = (
                    q_txt.endswith("?")
                    or bool(cur.get("correct"))
                    or bool(cur.get("has_marks"))
                    or bool(re.match(r"^(?:what|why|how|when|where|which|who|explain|describe|define|write|compare|list|state|differentiate|calculate|find)\b", q_txt, re.IGNORECASE))
                )
                if not looks_like_q:
                    cur = None
                    return
            norm = _normalize_question(cur)
            if norm:
                questions.append(norm)
        cur = None

    for line in lines:
        if not line or _is_noise_text(line):
            continue

        # Check option inside an active question BEFORE numbered question match so "1) Option" inside Q1 isn't a new Q
        if cur is not None:
            m_ow = opt_word_re.match(line)
            m_oa = opt_alpha_re.match(line)
            m_on = opt_num_re.match(line) if (not cur["correct"] and not q_explicit_re.match(line)) else None

            opt_text = None
            if m_ow:
                opt_text = m_ow.group(2).strip()
            elif m_oa:
                opt_text = (m_oa.group(2) or m_oa.group(4) or "").strip()
            elif m_on and (cur["options"] or from_excel):
                # Only treat "1) ..." / "2. ..." as a numbered option if it matches the next sequential option index
                if int(m_on.group(1)) == len(cur["options"]) + 1:
                    opt_text = m_on.group(2).strip()

            if opt_text:
                is_marked_correct = bool(correct_marker_re.search(opt_text))
                opt_text = correct_marker_re.sub("", opt_text).strip()
                if opt_text:
                    cur["options"].append(opt_text)
                    if is_marked_correct and not cur["correct"]:
                        cur["correct"] = str(len(cur["options"]))
                continue

        m_qe = q_explicit_re.match(line)
        m_qn = q_numbered_re.match(line) if not m_qe else None
        if m_qe or m_qn:
            q_body = (m_qe.group(2) if m_qe else m_qn.group(2)).strip()
            marks_val = 1.0
            has_marks = False
            m_mk = marks_re.search(q_body)
            if m_mk:
                marks_val = _parse_marks(m_mk.group(1), 1.0)
                q_body = q_body[:m_mk.start()].strip()
                has_marks = True
            _flush()
            cur = {
                "question_text": q_body,
                "options": [],
                "correct": "",
                "explanation": "",
                "evaluation_rubric": "",
                "marks": marks_val,
                "explicit_q": bool(m_qe),
                "has_marks": has_marks,
            }
            continue

        if cur is None:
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
            "Extract ONLY actual academic exam/quiz questions and their options/answers from the text below. "
            "Ignore any UI labels, greetings, system instructions, prompt templates, or commentary. "
            "If there are no real exam questions, return []. Return ONLY a valid JSON array. "
            "Each item must have keys: "
            '"question_type" ("mcq" or "paragraph"), '
            '"question_text" (string), '
            '"options" (array of strings for mcq, empty array [] for paragraph), '
            '"correct" (single option letter "A"/"B"/"C"/"D" or exact answer string), '
            '"marks" (number, default 1), '
            '"topic" (short string), '
            '"explanation" (string).\n\n'
            f"TEXT:\n{text_clean[:40000]}"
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
    Fetches a public Gemini chat share link, extracts clean conversation text
    (filtering out Google JS/Wiz metadata and prompt templates), and parses questions.
    """
    parsed = urlparse((url or "").strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return {"success": False, "needs_paste": False, "error": "Please enter a valid https:// Gemini share link."}

    if "gemini.google.com" in parsed.netloc.lower() and parsed.path.startswith("/app"):
        return {
            "success": False,
            "needs_paste": True,
            "error": (
                "This is a private Gemini chat URL (/app/...). Click Share -> Create public link "
                "(gemini.google.com/share/...) or copy-paste the quiz questions into 'Paste Text / Chat' below."
            ),
        }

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
    for tag in soup(["script", "style", "noscript"]):
        # Save AF_initDataCallback text before stripping scripts from DOM
        pass

    chunks = []
    # Extract AF_initDataCallback payloads ONLY (never arbitrary <script> tags)
    for script_tag in soup.find_all("script"):
        s_txt = script_tag.string or ""
        if "AF_initDataCallback" in s_txt:
            # Pull quoted string literals that look like readable multi-word text, skip JS/prompt noise
            for lit in re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', s_txt):
                if len(lit) < 12 or " " not in lit:
                    continue
                decoded = _unescape_js_text(lit).strip()
                if decoded and not _is_noise_text(decoded):
                    chunks.append(decoded)
        script_tag.decompose()

    for tag in soup(["style", "noscript"]):
        tag.decompose()

    visible_text = soup.get_text("\n", strip=True)
    if visible_text:
        clean_vis = "\n".join(ln for ln in visible_text.splitlines() if ln.strip() and not _is_noise_text(ln))
        if clean_vis:
            chunks.insert(0, clean_vis)

    combined = "\n".join(chunks)
    if "accounts.google.com" in resp.url or (len(visible_text) < 250 and "Enable JavaScript" in visible_text and len(combined) < 400):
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
            "error": (
                "No extractable questions were found in this Gemini link (interactive quizzes / private chats run in JS). "
                "Please copy the questions from Gemini and paste them below."
            ),
        }

    return {"success": True, "questions": questions, "count": len(questions)}
