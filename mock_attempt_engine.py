"""Pure attempt-selection and grading helpers shared by Test Series modes."""
from __future__ import annotations

import copy
import math
import random
from typing import Any


def _number(value: Any, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a number.") from None
    if not math.isfinite(result) or result < 0 or result > 100:
        raise ValueError(f"{label} must be between 0 and 100.")
    return result


def prepare_attempt(test: dict[str, Any], request: dict[str, Any], rng: Any = None) -> dict[str, Any]:
    """Create a self-contained attempt snapshot and apply optional shuffles safely."""
    questions = test.get("questions")
    if not isinstance(questions, list) or not questions:
        raise ValueError("This test has no questions.")
    total = len(questions)

    requested_count = request.get("question_count", total)
    if requested_count in (None, "", "all", "ALL"):
        count = total
    else:
        try:
            count = int(requested_count)
        except (TypeError, ValueError):
            raise ValueError("Question count must be a whole number or 'all'.") from None
        if count < 1 or count > total:
            raise ValueError(f"Question count must be between 1 and {total}.")

    duration_value = request.get("duration_minutes", test.get("duration_minutes", 120))
    try:
        duration = int(duration_value)
    except (TypeError, ValueError):
        raise ValueError("Duration must be a whole number of minutes.") from None
    if duration < 0 or duration > 600:
        raise ValueError("Duration must be between 0 and 600 minutes (0 disables the timer).")

    stored_marking = test.get("marking") if isinstance(test.get("marking"), dict) else {}
    requested_marking = request.get("marking") if isinstance(request.get("marking"), dict) else {}
    positive = _number(requested_marking.get("correct", stored_marking.get("correct", 4)), "Correct marks")
    negative = _number(requested_marking.get("incorrect", stored_marking.get("incorrect", 1)), "Incorrect penalty")

    mode = str(request.get("mode") or "exam").strip().lower()
    if mode not in {"exam", "practice"}:
        raise ValueError("Mode must be 'exam' or 'practice'.")

    shuffle_questions = bool(request.get("shuffle_questions", False))
    shuffle_options = bool(request.get("shuffle_options", False))
    randomizer = rng or random

    selected_indexes = list(range(total))
    if count < total:
        selected_indexes = randomizer.sample(selected_indexes, count)
    if shuffle_questions:
        randomizer.shuffle(selected_indexes)
    else:
        selected_indexes.sort()
    selected = [copy.deepcopy(questions[index]) for index in selected_indexes]

    for position, source_question in enumerate(selected):
        if not isinstance(source_question, dict):
            raise ValueError(f"Question {position + 1} is invalid.")
        question = copy.deepcopy(source_question)
        qid = question.get("id")
        if qid is None or str(qid).strip() == "":
            qid = question.get("question_id")
        if qid is None or str(qid).strip() == "":
            qid = position
        question["id"] = str(qid)

        options = question.get("options")
        if not isinstance(options, list) or len(options) < 2:
            raise ValueError(f"Question {position + 1} must have at least two options.")

        expected = question.get("correct", question.get("answer", question.get("answer_key")))
        if isinstance(expected, bool) or not isinstance(expected, (int, list)):
            raise ValueError(f"Question {position + 1} has an invalid correct-answer index.")
        expected_indexes = expected if isinstance(expected, list) else [expected]
        if not expected_indexes or any(
            isinstance(index, bool) or not isinstance(index, int) or index < 0 or index >= len(options)
            for index in expected_indexes
        ):
            raise ValueError(f"Question {position + 1} has an invalid correct-answer index.")

        if shuffle_options:
            order = list(range(len(options)))
            randomizer.shuffle(order)
            remap = {old_index: new_index for new_index, old_index in enumerate(order)}
            question["options"] = [options[index] for index in order]
            mapped = sorted(remap[index] for index in expected_indexes)
            question["correct"] = mapped if isinstance(expected, list) else mapped[0]
            question.pop("answer", None)
            question.pop("answer_key", None)
        else:
            question["options"] = list(options)
        selected[position] = question

    return {
        "mode": mode,
        "questions": selected,
        "question_count": len(selected),
        "duration_minutes": duration,
        "marking": {"correct": positive, "incorrect": negative},
        "shuffle_questions": shuffle_questions,
        "shuffle_options": shuffle_options,
    }


def public_question(question: dict[str, Any]) -> dict[str, Any]:
    """Hide answer keys and explanations until feedback or submitted review."""
    private_fields = {
        "correct", "answer", "answer_key", "correct_answer", "correct_index", "correct_indices",
        "explanation", "source_answer_note",
    }
    return {key: value for key, value in question.items() if key not in private_fields}


def evaluate_answer(question: dict[str, Any], answer: Any) -> dict[str, Any]:
    options = question.get("options") if isinstance(question.get("options"), list) else []
    expected = question.get("correct", question.get("answer", question.get("answer_key")))
    correct_indexes = expected if isinstance(expected, list) else [expected]
    selected_indexes = answer if isinstance(answer, list) else ([] if answer is None else [answer])
    valid = all(
        isinstance(index, int) and not isinstance(index, bool) and 0 <= index < len(options)
        for index in selected_indexes
    )
    if not isinstance(expected, (int, list)) or isinstance(expected, bool):
        raise ValueError("Question has an invalid correct-answer index.")
    is_correct = valid and set(selected_indexes) == set(correct_indexes)
    correct_text = ", ".join(str(options[index]) for index in correct_indexes if isinstance(index, int) and 0 <= index < len(options))
    return {
        "correct": bool(is_correct),
        "correct_indices": list(correct_indexes),
        "correct_index": correct_indexes[0] if len(correct_indexes) == 1 else None,
        "correct_answer": correct_text,
        "explanation": str(question.get("explanation") or ""),
        "source_answer_note": str(question.get("source_answer_note") or ""),
        "book_title": str(question.get("book_title") or question.get("book_tag") or ""),
        "book_reference": str(question.get("book_reference") or ""),
        "page_reference": str(question.get("page_reference") or ""),
        "reference_pages": question.get("reference_pages") if isinstance(question.get("reference_pages"), list) else [],
        "source_title": str(question.get("source_title") or ""),
        "source_date": str(question.get("source_date") or ""),
        "source_reference": str(question.get("source_reference") or question.get("source_url") or ""),
        "source_type": str(question.get("source_type") or question.get("source_mode") or ""),
    }


def grade_attempt(config: dict[str, Any], answers: dict[str, Any], time_taken: int = 0) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    questions = config.get("questions") if isinstance(config.get("questions"), list) else []
    marking = config.get("marking") if isinstance(config.get("marking"), dict) else {}
    positive = float(marking.get("correct", 4))
    negative = float(marking.get("incorrect", 1))
    correct_count = 0
    attempted = 0
    review: list[dict[str, Any]] = []

    for index, question in enumerate(questions):
        qid = str(question.get("id", question.get("question_id", index)))
        answer = answers.get(qid)
        details = evaluate_answer(question, answer)
        is_attempted = answer is not None and answer != []
        if is_attempted:
            attempted += 1
            correct_count += int(details["correct"])
        record = {
            "id": qid,
            "question": str(question.get("question") or question.get("text") or ""),
            "options": list(question.get("options") or []),
            "user_answer": answer,
            "is_correct": details["correct"] if is_attempted else None,
            "correct_index": details["correct_index"],
            "correct_indices": details["correct_indices"],
            "correct_answer": details["correct_answer"],
            "explanation": details["explanation"],
            "source_answer_note": details["source_answer_note"],
            "book_title": details["book_title"],
            "book_reference": details["book_reference"],
            "page_reference": details["page_reference"],
            "reference_pages": details["reference_pages"],
            "source_title": details["source_title"],
            "source_date": details["source_date"],
            "source_reference": details["source_reference"],
            "source_type": details["source_type"],
        }
        review.append(record)

    incorrect = attempted - correct_count
    total = len(questions)
    score = correct_count * positive - incorrect * negative
    maximum = total * positive
    result = {
        "total": total,
        "attempted": attempted,
        "correct": correct_count,
        "incorrect": incorrect,
        "unattempted": total - attempted,
        "score": score,
        "maximum": maximum,
        "percentage": (100 * score / maximum) if maximum else 0,
        "time_taken": max(0, int(time_taken)),
    }
    return result, review
