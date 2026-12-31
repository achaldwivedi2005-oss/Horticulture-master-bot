"""Question import, validation and duplicate checks for Horticulture Master.

This module is intentionally independent of Telegram and the database so its
parsing and validation rules can be tested before the bot uses them.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any

QUESTION_START = re.compile(
    r"^\s*(?:Q(?:UESTION)?\s*\.?\s*)?(\d{1,4})(?:\s*[).:-]\s*|\s+|$)(.*)$",
    re.I,
)
QUESTION_ID = re.compile(r"\b(?:question\s*id|qid)\s*[:#= -]+\s*([A-Za-z0-9_-]+)", re.I)
ANSWER_MARKER = re.compile(
    r"\b(?:correct\s*answer|answer\s*key|answer|ans|correct\s*option)\s*"
    r"[:= -]+\s*(?:option\s*|choice\s*)?\(?([A-E1-5])\)?\b",
    re.I,
)
EXPLANATION_MARKER = re.compile(r"^\s*(?:explanation|solution|rationale)\s*[:=-]\s*(.*)$", re.I)
REFERENCE_MARKER = re.compile(r"^\s*(?:reference|source)\s*[:：]\s*(.*?)\s*$", re.I)
TAG_MARKER = re.compile(r"^\s*tag\s*[:：]\s*(.*?)\s*$", re.I)
QUESTION_FORMAT_LABEL = re.compile(
    r"^\s*(?:\d{1,3}\s*[.)]\s*)?(?:\[\s*(?:direct|matching|assertion\s*[–-]\s*reason|assertion.?reason|statement|case.?based|sequence)\s*\]\s*|"
    r"\(?\s*(?:questions?\s+(?:direct|matching)|direct questions?)\s*\)?\s*\.?\s*)$",
    re.I,
)
OPTION_MARKER = re.compile(r"^\s*[✓✔☑✅]?\s*(?:\(([1-5])\)|([1-5])[).:-]|\(([A-E])\)|([A-E])[).:-])\s*(.*)$", re.I)
TICKS = "✓✔☑✅"


def _clean_line(value: str) -> str:
    value = unicodedata.normalize("NFKC", str(value or ""))
    value = value.replace("\u00a0", " ").replace("\u200b", "")
    return re.sub(r"\s+", " ", value).strip()


def split_question_blocks(raw_text: str) -> list[tuple[int | None, list[str]]]:
    """Split question headers while keeping numbered statements inside a question."""
    lines = [line.strip() for line in str(raw_text or "").replace("\r", "\n").split("\n")]
    blocks: list[tuple[int | None, list[str]]] = []
    current_number: int | None = None
    current: list[str] = []
    in_footer = False
    for raw in lines:
        line = _clean_line(raw)
        if not line:
            continue
        lower_line = line.lower()
        if "connect with horticulture master" in lower_line or "stay connected with horticulture master" in lower_line or "compiled & curated by" in lower_line:
            in_footer = True
            continue
        if in_footer:
            continue
        if "icar pyq series - join horticulture master" in lower_line or "© horticulture master prime" in lower_line or lower_line.startswith("available on:"):
            continue
        q_header = re.match(r"^\s*Q(?:UESTION)?\s*\.?\s*(\d{1,4})(?:\s*[).:-]\s*|\s+|$)(.*)$", line, re.I)
        bare_header = re.match(r"^\s*(\d{1,4})\s*[).:-]\s*(.*)$", line)
        # Parenthesized numeric options such as (1) are never question headers.
        if q_header:
            if current:
                blocks.append((current_number, current))
            current_number = int(q_header.group(1))
            first = _clean_line(q_header.group(2))
            current = [first] if first else []
            continue
        if bare_header:
            # A bare 1. starts a question only at the beginning or after a
            # completed A-D option set. Inside a statement question it remains content.
            completed_options = sum(
                1 for item in current
                if re.match(r"^\s*(?:\([1-5]\)|[A-E][).:-])", item, re.I)
            )
            current_text = " ".join(current)
            matching_layout = (
                bool(re.search(r"\bmatch\b", current_text, re.I))
                and bool(re.search(r"\bList\s*I\b", current_text, re.I))
                and bool(re.search(r"\bList\s*II\b", current_text, re.I))
            )
            if not current or (completed_options >= 2 and not matching_layout):
                if current:
                    blocks.append((current_number, current))
                current_number = int(bare_header.group(1))
                first = _clean_line(bare_header.group(2))
                current = [first] if first else []
                continue
        if current or current_number is not None:
            current.append(line)
        elif line.lower() not in {"section: horticulture", "horticulture", "question bank"}:
            current = [line]
            current_number = None
    if current:
        blocks.append((current_number, current))
    return blocks


def _is_matching_answer_choice(value: str) -> bool:
    """Recognize answer choices such as A) A-1, B-3, C-2, D-4."""
    pairs = re.findall(r"\b[A-D]\s*[-–:=]\s*[1-4]\b", value, re.I)
    return len(pairs) >= 2


def _is_statement_answer_choice(line: str, option_text: str) -> bool:
    """Distinguish A-D answer choices from lettered List-I entries."""
    # Prime DOCX uses A) for choices and A. for List-I labels.
    if re.match(r"^\s*[A-D]\)\s*", line, re.I):
        return True
    return bool(re.match(r"^\s*(?:both statements|only\s+[1-4]|all\s+(?:the\s+)?(?:four|above)|statement\s+[1-4])\b", option_text, re.I))


def _format_matching_stem(question: str) -> str:
    """Normalize manual List-I/List-II text into explicit side-by-side rows."""
    if not re.search(r"\bmatch\b", question, re.I) or not re.search(r"List\s*I\b", question, re.I):
        return question
    rows = []
    pair_pattern = re.compile(r"(?:^|\s)([A-D])[.)]\s*(.*?)\s+([1-4])[.)]\s*(.*?)(?=\s+[A-D][.)]\s|$)", re.I)
    for line in question.splitlines():
        for inline in pair_pattern.finditer(line):
            rows.append((inline.group(1).upper() + ". " + inline.group(2).strip(),
                         inline.group(3) + ". " + inline.group(4).strip()))
    if rows:
        intro = re.split(r"List\s*I\b", question, maxsplit=1, flags=re.I)[0].rstrip(" :|")
        table = ["List I | List II"] + [left + " | " + right for left, right in rows]
        return (intro + "\n\n" if intro else "") + "\n".join(table)

    lines = [line.strip() for line in question.splitlines() if line.strip()]
    list_i = next((i for i, line in enumerate(lines) if re.search(r"List\s*I\b", line, re.I)), None)
    list_ii = next((i for i, line in enumerate(lines) if re.search(r"List\s*II\b", line, re.I)), None)
    if list_i is None or list_ii is None or list_ii <= list_i:
        return question
    left = []
    right = []
    for line in lines[list_i + 1:list_ii]:
        match = re.match(r"^([A-D])[.)]\s*(.+)$", line, re.I)
        if match:
            left.append(match.group(1).upper() + ". " + match.group(2).strip())
    for line in lines[list_ii + 1:]:
        match = re.match(r"^([1-4])[.)]\s*(.+)$", line)
        if match:
            right.append(match.group(1) + ". " + match.group(2).strip())
    if not left or not right:
        return question
    intro = lines[:list_i]
    header = ["List I | List II"]
    header.extend((left[i] + " | " + right[i]) for i in range(min(len(left), len(right))))
    return ("\n".join(intro) + "\n\n" if intro else "") + "\n".join(header)




def extract_matching_structure(question: str | list[str]) -> dict[str, Any] | None:
    """Extract separate List-I/List-II rows from matching-question text."""
    raw = "\n".join(question) if isinstance(question, list) else str(question or "")
    if not re.search(r"\bmatch\b", raw, re.I) or not re.search(r"\blist\s*[- ]?i\b", raw, re.I):
        return None
    expanded = raw.replace("\r\n", "\n").replace("\r", "\n")
    if "\n" not in expanded:
        expanded = re.sub(r"\s+([A-D])[.)]\s+", r"\n\1. ", expanded)
        expanded = re.sub(r"\s+((?:IV|III|II|I|V|[1-5]))[.)]\s+", r"\n\1. ", expanded)
    left_rows: list[tuple[str, str]] = []
    right_rows: list[tuple[str, str]] = []
    stem_lines: list[str] = []
    left_title, right_title = "List I", "List II"
    for raw_line in expanded.splitlines():
        line = _clean_line(raw_line)
        if not line:
            continue
        if re.match(r"^List\s*[- ]?I\s*\|\s*List\s*[- ]?II$", line, re.I):
            continue
        pipe_titles = re.match(
            r"^List\s*[- ]?I\s*(?:\((.*?)\))?\s*\|\s*List\s*[- ]?II\s*(?:\((.*?)\))?$",
            line, re.I
        )
        if pipe_titles:
            left_title = "List I" + (": " + pipe_titles.group(1).strip() if pipe_titles.group(1) else "")
            right_title = "List II" + (": " + pipe_titles.group(2).strip() if pipe_titles.group(2) else "")
            continue
        both_titles = re.match(r"^List\s*[- ]?I\s*[:.\-]?\s*(.*?)\s+List\s*[- ]?II\s*[:.\-]?\s*(.*?)$", line, re.I)
        if both_titles:
            if both_titles.group(1).strip():
                left_title += ": " + both_titles.group(1).strip()
            if both_titles.group(2).strip():
                right_title += ": " + both_titles.group(2).strip()
            continue
        left_heading = re.match(r"^List\s*[- ]?I\s*[:.\-]?\s*(.*?)$", line, re.I)
        if left_heading:
            if left_heading.group(1).strip():
                left_title += ": " + left_heading.group(1).strip()
            continue
        right_heading = re.match(r"^List\s*[- ]?II\s*[:.\-]?\s*(.*?)$", line, re.I)
        if right_heading:
            if right_heading.group(1).strip():
                right_title += ": " + right_heading.group(1).strip()
            continue
        combined = re.match(r"^([A-D])[.)]\s*(.+?)\s+((?:IV|III|II|I|V|[1-5]))[.)]\s*(.+)$", line, re.I)
        if combined:
            left_rows.append((combined.group(1).upper(), combined.group(2).strip().rstrip(" |").rstrip()))
            right_rows.append((combined.group(3).upper(), combined.group(4).strip()))
            continue
        left = re.match(r"^([A-D])[.)]\s*(.+)$", line, re.I)
        if left:
            left_rows.append((left.group(1).upper(), left.group(2).strip()))
            continue
        right = re.match(r"^(?:\(([1-5]|IV|III|II|I|V)\)|([1-5]|IV|III|II|I|V)[).])\s*(.+)$", line, re.I)
        if right:
            right_rows.append(((right.group(1) or right.group(2)).upper(), right.group(3).strip()))
            continue
        stem_lines.append(line)
    if len(left_rows) < 2 or len(left_rows) != len(right_rows):
        return None
    return {
        "question": _clean_line(" ".join(stem_lines)),
        "matching_rows": [
            {"left_marker": left_rows[i][0], "left": left_rows[i][1],
             "right_marker": right_rows[i][0], "right": right_rows[i][1]}
            for i in range(len(left_rows))
        ],
        "list1_title": left_title,
        "list2_title": right_title,
    }


def _is_sequence_answer_choice(value: str) -> bool:
   """Recognize a complete numeric ordering such as 2 → 3 → 4 → 1."""
   text = _clean_line(value)
   numbers = re.findall(r"\d+", text)
   residue = re.sub(r"\d+|[→➜➝>,;\/\-–]|\s", "", text)
   if residue or not 2 <= len(numbers) <= 10 or len(set(numbers)) != len(numbers):
       return False
   return set(numbers) == {str(number) for number in range(1, len(numbers) + 1)}


def normalize_sequence_question(
   question: str, options: list[Any], correct: int | None
) -> tuple[str, list[str], int | None]:
   """Repair sequence MCQs where action steps were accidentally parsed as choices.

   A valid repair requires exactly four complete ordering choices. The remaining
   option-like lines are moved into the stem in their original appearance order.
   If the answer key points to a step rather than an ordering choice, the item is
   rejected instead of silently changing its answer.
   """
   text = str(question or "").strip()
   clean_options = [_clean_line(value) for value in (options or []) if _clean_line(value)]
   if not re.search(r"\b(?:arrange|sequence|order)\b", text, re.I) or len(clean_options) <= 4:
       return text, clean_options, correct

   sequence_indices = [
       index for index, option in enumerate(clean_options)
       if _is_sequence_answer_choice(option)
   ]
   step_indices = [index for index in range(len(clean_options)) if index not in sequence_indices]
   if len(sequence_indices) != 4 or not 2 <= len(step_indices) <= 5:
       return text, clean_options, correct

   if isinstance(correct, int) and not isinstance(correct, bool) and correct >= 0:
       if correct not in sequence_indices:
           return text, [], None
       correct = sequence_indices.index(correct)

   steps = [clean_options[index] for index in step_indices]
   if not all(step.casefold() in text.casefold() for step in steps):
       step_block = "\n".join(f"{index}. {step}" for index, step in enumerate(steps, 1))
       text += "\n\nSteps to arrange:\n" + step_block
   return text, [clean_options[index] for index in sequence_indices], correct


def parse_question_block(lines: list[str], question_number: int | None = None) -> dict[str, Any] | None:
    question_lines: list[str] = []
    options: list[str] = []
    explanation_lines: list[str] = []
    answer: int | None = None
    source_id: str | None = None
    custom_tag: str | None = None
    reference_text: str | None = None
    in_explanation = False
    section_mode: str | None = None
    section_mode_done = False
    matching_question = any(re.search(r"\bmatch\b", _clean_line(value), re.I) for value in lines[:3])

    # In both ICAR PDF layouts, lettered List-I / statement rows can precede
    # a separate "Choose the correct answer" line. Treat those rows as stem
    # content until that instruction, rather than as the first MCQ options.
    instruction_pattern = re.compile(
        r"choose|select the correct|which of the statements|which of the following statements|in light of the above statements",
        re.I,
    )
    instruction_index = next(
        (index for index, value in enumerate(lines) if instruction_pattern.search(_clean_line(value))),
        None,
    )
    if instruction_index is not None:
        has_lettered_stem = any(
            (match := OPTION_MARKER.match(_clean_line(value))) is not None
            and bool(match.group(3) or match.group(4))
            for value in lines[:instruction_index]
        )
        has_answer_choices_after_instruction = sum(
            OPTION_MARKER.match(_clean_line(value)) is not None
            for value in lines[instruction_index + 1:]
        ) >= 2
        if has_lettered_stem and has_answer_choices_after_instruction:
            section_mode = "list"

    for raw in lines:
        line = _clean_line(raw)
        if not line:
            continue
        # Ignore structural/type labels in Word/PDF exports; these are not question text.
        if QUESTION_FORMAT_LABEL.match(line):
            continue
        # A question tag may appear on its own line or after the Reference text.
        inline_tag = re.search(r"\bTag\s*[:：]\s*(.+)$", line, re.I)
        if inline_tag:
            custom_tag = inline_tag.group(1).strip()[:80] or custom_tag
            line = line[:inline_tag.start()].rstrip(" |;,-")
            if not line:
                continue
        tag_match = TAG_MARKER.match(line)
        if tag_match:
            custom_tag = tag_match.group(1).strip()[:80] or custom_tag
            continue
        reference_match = REFERENCE_MARKER.match(line)
        if reference_match:
            reference_text = reference_match.group(1).strip()[:500] or reference_text
            continue
        id_match = QUESTION_ID.search(line)
        if id_match:
            source_id = id_match.group(1)
            line = QUESTION_ID.sub("", line).strip()
            if not line:
                continue

        answer_match = ANSWER_MARKER.search(line)
        if answer_match:
            token = answer_match.group(1).upper()
            answer = int(token) - 1 if token.isdigit() else ord(token) - 65
            line = ANSWER_MARKER.sub("", line).strip()
            if not line:
                continue

        exp_match = EXPLANATION_MARKER.match(line)
        if exp_match:
            in_explanation = True
            if exp_match.group(1):
                explanation_lines.append(exp_match.group(1))
            continue

        if in_explanation:
            explanation_lines.append(line)
            continue

        # "Options:" labels the answer section; it is not part of the question stem.
        if re.match(r"^Options?\s*[:：]?\s*$", line, re.I):
            continue

        option_match = OPTION_MARKER.match(line)
        if not options and section_mode is None and not section_mode_done:
            head = " ".join(question_lines).lower()
            if re.search(r"\bmatch\b", head):
                section_mode = "match"
                matching_question = True
            elif re.search(r"\bconsider the following\b|\bfollowing statements?\b|\bstatement\s*(?:1|i)\s*[:.)]", head):
                section_mode = "statements"
            elif re.search(r"\b(?:arrange|sequence|order)\b", head):
                section_mode = "sequence"
        if section_mode and instruction_pattern.search(line):
            question_lines.append(line)
            section_mode = None
            section_mode_done = True
            continue
        if section_mode == "match" and option_match and _is_matching_answer_choice(option_match.group(5)):
            # Some DOCX sources omit the instruction line before the four matching choices.
            section_mode = None
            section_mode_done = True
        elif section_mode == "statements" and option_match and _is_statement_answer_choice(line, option_match.group(5)):
            # A) answer choices must not be swallowed into the statement stem.
            section_mode = None
            section_mode_done = True
        elif section_mode == "sequence" and option_match and _is_sequence_answer_choice(option_match.group(5)):
            # Numbered action steps stay in the stem; complete permutations are choices.
            section_mode = None
            section_mode_done = True
        if section_mode and option_match:
            # List-I/List-II labels and numbered statements belong to the stem.
            question_lines.append(line)
            continue
        if option_match:
            marker = option_match.group(1) or option_match.group(2) or option_match.group(3) or option_match.group(4)
            text = option_match.group(5).strip()
            marked_answer = any(tick in line for tick in TICKS)
            text = re.sub(r"[✓✔☑✅]", "", text).strip()
            text = re.sub(r"\s+", " ", text)
            if not text:
                continue
            if marked_answer:
                answer = len(options)
            options.append(text)
            continue

        # Tick can be printed immediately before an option marker or after the option text.
        if options and any(tick in line for tick in TICKS):
            cleaned = re.sub(r"[✓✔☑✅]", "", line).strip()
            if cleaned:
                options[-1] += " " + cleaned
            answer = len(options) - 1
        elif options:
            options[-1] += " " + line
        else:
            question_lines.append(line)

    # Preserve structural lines in statement, assertion-reason and matching stems.
    # Joining with spaces used to collapse all numbered statements into one paragraph.
    matching_data = extract_matching_structure(question_lines) if matching_question else None
    question_parts = [_clean_line(line) for line in question_lines if _clean_line(line)]
    question = matching_data["question"] if matching_data else "\n".join(question_parts)
    question = re.sub(r"^(?:Q(?:uestion)?\s*\.?\s*)?\d{1,4}\s*[).:-]\s*", "", question, flags=re.I)
    question = re.sub(r"(?i)(?<!\n)\s+(Assertion\s*\(A\)\s*:)", r"\n\1", question)
    question = re.sub(r"(?i)(?<!\n)\s+(Reason\s*\(R\)\s*:)", r"\n\1", question)
    question = re.sub(r"(?<!\n)\s+([1-9][.)]\s+)", r"\n\1", question)
    question = re.sub(r"(?i)(?<!\n)\s+(List\s*I\s*(?:\||/|and|&)\s*List\s*II)", r"\n\1", question)
    question = re.sub(r"\n{3,}", "\n\n", question).strip()
    if not matching_data:
        question = _format_matching_stem(question)
    options = [_clean_line(re.sub(r"[✓✔☑✅]", "", item)) for item in options]
    options = [item for item in options if item]
    question, options, answer = normalize_sequence_question(question, options, answer)
    if re.search(r"\b(?:arrange|sequence|order)\b", question, re.I) and len(options) > 4:
        return None

    if not question or len(options) < 2:
        return None

    item: dict[str, Any] = {
        "question": question,
        "options": options,
        "explanation": _clean_line(" ".join(explanation_lines)),
    }
    if matching_data:
        item.update({key: matching_data[key] for key in ("matching_rows", "list1_title", "list2_title")})
    if question_number is not None:
        item["source_number"] = question_number
    if source_id:
        item["source_question_id"] = source_id
    if custom_tag:
        item["tag"] = custom_tag
        item["admin_tag"] = custom_tag
        item["admin_tag_enabled"] = True
    if reference_text:
        item["reference"] = reference_text
        item["book_reference"] = reference_text
    if answer is not None and 0 <= answer < len(options):
        item["correct"] = answer
    else:
        # Missing answer is explicit; never default it to option A.
        item["answer_missing"] = True
    return item


def _parse_answer_key(key_text: str) -> dict[int, int]:
    """Read compact two-column or multi-column Q.No / Ans answer-key tables."""
    header = re.search(r"(?i)q\s*\.?\s*no", key_text)
    data = key_text[header.end():] if header else key_text
    tokens = re.findall(r"(?<![A-Za-z])(?:\d{1,3}|[A-D])(?![A-Za-z])", data, re.I)
    answer_map: dict[int, int] = {}
    for index in range(0, len(tokens) - 1, 2):
        number, letter = tokens[index], tokens[index + 1].upper()
        if number.isdigit() and letter in "ABCD":
            answer_map[int(number)] = ord(letter) - 65
    return answer_map


def parse_question_text(raw_text: str, deduplicate: bool = True) -> dict[str, Any]:
    raw_text = str(raw_text or "")
    answer_key: dict[int, int] = {}
    key_marker = re.search(r"(?im)^\s*ANSWER\s+KEY\s*$", raw_text)
    question_text = raw_text
    if key_marker:
        question_text = raw_text[:key_marker.start()]
        answer_key = _parse_answer_key(raw_text[key_marker.end():])
    blocks = split_question_blocks(question_text)
    parsed = []
    for number, lines in blocks:
        item = parse_question_block(lines, number)
        if item:
            if "correct" not in item and number in answer_key:
                item["correct"] = answer_key[number]
                item.pop("answer_missing", None)
            parsed.append(item)
    # Uploads may preserve repeated source questions; other callers keep the old cleanup.
    if deduplicate:
        seen: set[str] = set()
        unique = []
        for item in parsed:
            key = question_fingerprint(item)
            if key not in seen:
                seen.add(key)
                unique.append(item)
    else:
        unique = parsed
    return {"questions": unique, "detected_blocks": len(blocks), "parsed": len(unique),
            "missing_answers": sum(bool(q.get("answer_missing")) for q in unique),
            "answer_key_entries": len(answer_key)}


def extract_pdf_text(data: bytes) -> str:
    try:
        import fitz
        pdf = fitz.open(stream=data, filetype="pdf")
        pages = []
        for page in pdf:
            page_lines = []
            for block in page.get_text("dict").get("blocks", []):
                if block.get("type") != 0:
                    continue
                for line in block.get("lines", []):
                    spans = line.get("spans", [])
                    value = "".join(s.get("text", "") for s in spans).strip()
                    if not value:
                        continue
                    # Preserve a green-highlighted/check-mark answer from source PDFs.
                    if any(_is_green(s.get("color")) for s in spans) and re.match(r"^\s*(?:\(?[A-E1-5][).:-])", value, re.I):
                        value = "✓ " + value
                    page_lines.append(value)
            pages.append("\n".join(page_lines))
        text = "\n".join(pages).strip()
        if text:
            return text
    except Exception:
        pass
    try:
        from PyPDF2 import PdfReader
        from io import BytesIO
        return "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(data)).pages)
    except Exception as exc:
        raise ValueError("Could not read this PDF. If it is scanned, use OCR before import.") from exc


def _is_green(value: Any) -> bool:
    try:
        if isinstance(value, int):
            r, g, b = (value >> 16) & 255, (value >> 8) & 255, value & 255
        else:
            value = str(value or "").lstrip("#")
            if len(value) != 6:
                return False
            r, g, b = int(value[:2], 16), int(value[2:4], 16), int(value[4:], 16)
        return g >= 70 and g > r * 1.15 and g > b * 1.15
    except (TypeError, ValueError):
        return False


def extract_docx_text(data: bytes) -> str:
    """Extract Word paragraphs and tables in their original document order."""
    try:
        from io import BytesIO
        from docx import Document
        from docx.text.paragraph import Paragraph
        from docx.table import Table
        from docx.oxml.text.paragraph import CT_P
        from docx.oxml.table import CT_Tbl

        def paragraph_text(paragraph: Any) -> str:
            value = paragraph.text
            is_green = False
            for run in paragraph.runs:
                color = getattr(getattr(run.font, "color", None), "rgb", None)
                highlight = str(getattr(run.font, "highlight_color", "") or "").upper()
                if _is_green(str(color or "")) or "GREEN" in highlight:
                    is_green = True
                    break
            if is_green and re.match(r"^\s*(?:\(?[A-E1-5][).:-])", value, re.I):
                value = "✓ " + value
            return value

        doc = Document(BytesIO(data))
        lines: list[str] = []
        for child in doc.element.body.iterchildren():
            if isinstance(child, CT_P):
                value = paragraph_text(Paragraph(child, doc))
                if value.strip():
                    lines.append(value)
            elif isinstance(child, CT_Tbl):
                table = Table(child, doc)
                for row in table.rows:
                    row_values = []
                    seen_cells = set()
                    for cell in row.cells:
                        cell_key = id(cell._tc)
                        if cell_key in seen_cells:
                            continue
                        seen_cells.add(cell_key)
                        values = [paragraph_text(p) for p in cell.paragraphs if p.text.strip()]
                        if values:
                            row_values.append(" ".join(values))
                    if row_values:
                        lines.append(" | ".join(row_values))
        return "\n".join(lines)
    except Exception as exc:
        raise ValueError("Could not read this Word document.") from exc


def question_fingerprint(question: dict[str, Any]) -> str:
    text = " ".join([str(question.get("question", "")), *map(str, question.get("options", []))])
    normalized = re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower())
    normalized = " ".join(normalized.split())
    return hashlib.sha256(normalized.encode()).hexdigest()


def is_duplicate(candidate: dict[str, Any], existing: list[dict[str, Any]], threshold: float = 0.91) -> tuple[bool, str | None, float]:
    candidate_text = _similarity_text(candidate)
    candidate_stem = _similarity_text({"question": candidate.get("question", ""), "options": []})
    candidate_hash = question_fingerprint(candidate)
    best_score, best_label = 0.0, None
    for index, item in enumerate(existing):
        if question_fingerprint(item) == candidate_hash:
            return True, str(item.get("source_question_id") or item.get("id") or f"existing-{index+1}"), 1.0
        other = _similarity_text(item)
        other_stem = _similarity_text({"question": item.get("question", ""), "options": []})
        if not candidate_text or not other:
            continue
        full_score = SequenceMatcher(None, candidate_text, other).ratio()
        a, b = set(candidate_text.split()), set(other.split())
        full_overlap = len(a & b) / max(1, len(a | b))
        stem_score = SequenceMatcher(None, candidate_stem, other_stem).ratio() if candidate_stem and other_stem else 0.0
        sa, sb = set(candidate_stem.split()), set(other_stem.split())
        stem_overlap = len(sa & sb) / max(1, len(sa | sb))
        score = max(full_score, full_overlap, stem_score, stem_overlap)
        if score > best_score:
            best_score = score
            best_label = str(item.get("source_question_id") or item.get("id") or f"existing-{index+1}")
    return best_score >= threshold, best_label, round(best_score, 4)


def _similarity_text(question: dict[str, Any]) -> str:
    value = " ".join([str(question.get("question", "")), *map(str, question.get("options", []))])
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", value).split())


def build_generation_prompt(topic: str, count: int, level: str, formats: list[str],
                            source_text: str = "", custom_prompt: str = "", existing_questions: list[dict[str, Any]] | None = None) -> str:
    format_map = {
        "direct": "Direct conceptual/factual MCQs",
        "matching": "Match List-I with List-II",
        "assertion_reason": "Assertion and Reason with standard four choices",
        "four_statement": "Exactly four numbered statements and correct-combination options",
        "sequence": "Sequence/order questions: put all numbered action steps in the question stem and provide exactly four complete candidate sequences as choices A-D",
        "multiple_correct": "Multiple statements with one correct combination option (single correct option index)",
        "case_based": "Application or case-based MCQs",
        "fill_blank": "Fill in the blank MCQs",
    }
    selected = "\n".join("- " + format_map.get(x, x) for x in formats or ["direct"])
    source_rule = (
        "Use ONLY the supplied source text. Do not add facts from outside the source. "
        "If the source does not support an answer, omit that candidate rather than guessing.\n"
        if source_text else
        "Use reliable horticulture/agriculture subject knowledge; avoid unsupported claims.\n"
    )
    return (
        f"Create exactly {int(count)} new, high-quality MCQs about: {topic}.\n"
        f"Difficulty: {level}.\nQuestion formats:\n{selected}\n"
        f"{source_rule}"
        'Return ONLY valid JSON: {"questions":[{"question":"...",'
        '"options":["...","...","...","..."],"correct":0,"explanation":"..."}]}. '
        "Every generated MCQ must have exactly four answer options, A-D, with exactly one correct answer. "
        "For sequence/order questions, place every numbered action or process step in the question stem; the four options must each be a complete alternative ordering of those step numbers. "
        "Never place an individual action step in the options, never mix step descriptions with sequence combinations, and never return more or fewer than four choices. "
        "The correct value is a zero-based option index. Never include answer key letters inside the question. Keep all statements, matching lists and options complete. "
        "Do not repeat or paraphrase any existing question supplied below. "
        f"Existing-question exclusion set (do not reproduce): {json.dumps([_similarity_text(q)[:220] for q in (existing_questions or [])[:500]], ensure_ascii=False)}\n"
        f"Additional admin instructions: {custom_prompt[:4000]}\n"
        f"Source material (exclusive basis when supplied): {source_text[:60000]}\n"
        "No preamble, no markdown fences, no model/provider names, and no references unless explicitly supported by the source."
    )


def validate_generated_questions(value: Any, count: int) -> list[dict[str, Any]]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            match = re.search(r"\{[\s\S]*\}", value)
            if not match:
                raise ValueError("Generated output was not valid JSON.")
            value = json.loads(match.group(0))
    questions = value.get("questions", value) if isinstance(value, dict) else value
    if not isinstance(questions, list):
        raise ValueError("No question list was returned.")
    clean = []
    for item in questions:
        if not isinstance(item, dict):
            continue
        q = str(item.get("question", "")).strip()
        options = item.get("options")
        correct = item.get("correct")
        if not q or not isinstance(options, list) or len(options) < 2:
            continue
        if not isinstance(correct, int) or isinstance(correct, bool) or not 0 <= correct < len(options):
            continue
        q, options, correct = normalize_sequence_question(q, options, correct)
        if len(options) != 4 or not isinstance(correct, int) or not 0 <= correct < 4:
            continue
        clean.append({"question": q, "options": [str(x).strip() for x in options],
                      "correct": correct, "explanation": str(item.get("explanation") or "").strip()})
        if len(clean) >= count:
            break
    if not clean:
        raise ValueError("No complete questions with verified answer indexes were returned.")
    return clean

class BulkQuestionEditError(ValueError):
    """Validation error returned before any bulk question rows are written."""

    def __init__(self, code: str, *, status: int = 400, details: dict[str, Any] | None = None):
        super().__init__(code)
        self.code = code
        self.status = status
        self.details = details or {}


def prepare_bulk_question_updates(rows: list[Any], payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and prepare a complete batch before the caller writes any row.

    Each row must expose question_id and question_json fields (for example,
    a sqlite3.Row). The returned updates are JSON strings ready for the
    transaction. A validation failure rejects the whole batch before writes.
    """
    if not isinstance(payload, dict):
        raise BulkQuestionEditError("invalid_bulk_payload")

    requested_correct = payload.get("correct") if "correct" in payload else None
    if requested_correct is not None and (
        not isinstance(requested_correct, int)
        or isinstance(requested_correct, bool)
        or requested_correct < 0
    ):
        raise BulkQuestionEditError("invalid_correct_answer")

    metadata_keys = ("book_tag", "book_author", "book_edition", "chapter_tag", "source_tag", "tag")
    explanation = payload.get("explanation") if "explanation" in payload else None
    golden = payload.get("is_golden") if "is_golden" in payload else None
    if golden is not None and not isinstance(golden, bool):
        raise BulkQuestionEditError("invalid_golden_flag")

    changed_any = (
        requested_correct is not None
        or explanation is not None
        or golden is not None
        or any(key in payload for key in metadata_keys)
    )
    if not changed_any:
        raise BulkQuestionEditError("no_bulk_changes")

    updates: list[tuple[str, str]] = []
    for row in rows:
        question_id = str(row["question_id"])
        try:
            question = json.loads(row["question_json"] or "{}")
        except (TypeError, ValueError, json.JSONDecodeError):
            question = {}
        if not isinstance(question, dict):
            question = {}

        if requested_correct is not None:
            options = question.get("options") or []
            option_count = len(options) if isinstance(options, (list, tuple)) else 0
            if requested_correct >= option_count:
                raise BulkQuestionEditError(
                    "correct_answer_out_of_range",
                    details={
                        "question_id": question_id,
                        "option_count": option_count,
                    },
                )
            question["correct"] = requested_correct
            question.pop("answer_missing", None)

        if explanation is not None:
            question["explanation"] = str(explanation).strip()[:8000]

        for key in metadata_keys:
            if key in payload:
                value = str(payload.get(key) or "").strip()[:300]
                if value:
                    question[key] = value
                else:
                    question.pop(key, None)

        updates.append((json.dumps(question, ensure_ascii=False), question_id))

    return {
        "updates": updates,
        "correct_updated": requested_correct is not None,
        "explanation_updated": explanation is not None,
        "golden_updated": golden is not None,
        "is_golden": golden,
    }


def normalize_practice_question_for_import(raw_question: Any, question_type: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Normalize and validate one Question Bank item without writing it to storage.

    Returns the normalized question and a comparable object for duplicate checks.
    Flashcards use their Front/Back pair; MCQ-like types require options and a
    correct answer index. True/False accepts boolean or text answers as well.
    """
    if not isinstance(raw_question, dict):
        raise ValueError("Question must be an object.")
    q = dict(raw_question)
    kind = str(question_type or "mcq").strip().lower()

    if kind == "flashcard":
        front = str(q.get("front") or q.get("question") or q.get("text") or "").strip()
        back = str(q.get("back") or q.get("answer") or "").strip()
        if not front or not back:
            raise ValueError("Flashcards require both Front and Back.")
        q.update({"front": front, "back": back, "question": front})
        return q, {"question": front, "options": [back]}

    question = str(q.get("question") or q.get("text") or "").strip()
    if not question:
        raise ValueError("Question text is required.")

    options = q.get("options")
    if kind == "truefalse" and not options:
        options = ["True", "False"]
    if not isinstance(options, list) or len(options) < 2 or any(not str(option).strip() for option in options):
        raise ValueError("At least two non-empty options are required.")

    correct = q.get("correct", q.get("answer", q.get("answer_key")))
    if kind == "truefalse":
        if isinstance(correct, bool):
            correct = 0 if correct else 1
        elif isinstance(correct, str) and correct.strip().lower() in ("true", "false"):
            correct = 0 if correct.strip().lower() == "true" else 1
    elif isinstance(correct, str) and len(correct.strip()) == 1 and correct.strip().upper() in "ABCDE":
        correct = ord(correct.strip().upper()) - 65
    elif isinstance(correct, list):
        correct = [
            ord(value.strip().upper()) - 65 if isinstance(value, str) and len(value.strip()) == 1 and value.strip().upper() in "ABCDE" else value
            for value in correct
        ]

    if q.get("answer_missing") or not isinstance(correct, (int, list)) or isinstance(correct, bool):
        raise ValueError("Correct answer is missing or invalid.")
    if isinstance(correct, list):
        valid_correct = bool(correct) and all(
            isinstance(value, int) and not isinstance(value, bool) and 0 <= value < len(options)
            for value in correct
        )
    else:
        valid_correct = 0 <= correct < len(options)
    if not valid_correct:
        raise ValueError("Correct answer must refer to an available option.")

    q.update({
        "question": question,
        "options": [str(option).strip() for option in options],
        "correct": correct,
    })
    q.pop("answer_missing", None)
    return q, q
