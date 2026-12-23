"""Pure helpers for building live-quiz report and leaderboard rows."""

from functools import lru_cache


def build_live_quiz_ranking(players, participant_registry):
    """Return ranked, channel-eligible participants, including verified zero-score users.

    Participants with an explicit failed or unavailable channel check are excluded.
    Older sessions without a participant registry keep their existing scored rows.
    """
    players = players if isinstance(players, dict) else {}
    participant_registry = participant_registry if isinstance(participant_registry, dict) else {}
    ranking_by_uid = {}

    for participant_id, profile in participant_registry.items():
        participant_id = str(participant_id)
        if not isinstance(profile, dict):
            profile = {"name": str(profile or "")}
        player = players.get(participant_id, {})
        player = player if isinstance(player, dict) else {}
        if profile.get("is_admin") is True:
            ranking_by_uid[participant_id] = {
                "uid": participant_id,
                "name": "ADMIN",
                "is_admin": True,
                "score": 0,
                "correct": 0,
                "wrong": 0,
                "fast": 0,
                "time": 0,
            }
            continue

        participant_name = str(profile.get("name") or player.get("name") or "").strip()
        if not participant_name:
            continue

        channel_required = profile.get("channel_required")
        if channel_required is True:
            eligible = (
                profile.get("channel_member") is True
                or profile.get("eligibility") == "eligible"
            )
        elif channel_required is False:
            eligible = True
        else:
            eligible = participant_id in players

        if not eligible:
            continue

        ranking_by_uid[participant_id] = {
            "uid": participant_id,
            "name": participant_name,
            "score": float(player.get("score", 0) or 0),
            "correct": int(player.get("correct", 0) or 0),
            "wrong": int(player.get("wrong", 0) or 0),
            "fast": int(player.get("fast_count", 0) or 0),
            "time": float(player.get("time_taken", 0) or 0),
        }

    # Interrupted/legacy sessions may have scored players but no participant record.
    for uid, player in players.items():
        uid = str(uid)
        if uid in participant_registry or uid in ranking_by_uid:
            continue
        player = player if isinstance(player, dict) else {}
        ranking_by_uid[uid] = {
            "uid": uid,
            "name": str(player.get("name") or "Unknown"),
            "score": float(player.get("score", 0) or 0),
            "correct": int(player.get("correct", 0) or 0),
            "wrong": int(player.get("wrong", 0) or 0),
            "fast": int(player.get("fast_count", 0) or 0),
            "time": float(player.get("time_taken", 0) or 0),
        }

    ranking = list(ranking_by_uid.values())
    ranking.sort(
        key=lambda row: (
            bool(row.get("is_admin")),
            -float(row.get("score", 0) or 0),
            float(row.get("time", 0) or 0),
        )
    )
    return ranking


def normalize_word_report_branding(report_settings):
    """Apply the approved Horticulture Master-only brand to live quiz reports."""
    settings = dict(report_settings or {})
    settings["title"] = "Horticulture Master"
    settings["header"] = ""
    settings["footer"] = "Conducted by Horticulture Master Team"
    settings["watermark"] = ""
    return settings



def record_unauthenticated_answer(
    session,
    poll_id,
    user_id,
    user_name,
    question_index,
    question,
    selected_index,
    time_spent,
    mark_correct=4,
    mark_wrong=-1,
    fast_threshold=5.0,
    speed_bonus_enabled=True,
):
    """Save an unsubscribed participant's quiz metrics for the report only.

    This intentionally does not award XP, coins, referrals, or user-history updates.
    The answer is deduplicated using the same per-poll registry as authenticated
    participants, so a Telegram poll update cannot be counted twice.
    """
    answered = session.setdefault("answered", {})
    poll_users = answered.setdefault(poll_id, [])
    if user_id in poll_users or str(user_id) in poll_users:
        return False
    poll_users.append(user_id)

    uid = str(user_id)
    report_players = session.setdefault("unauthenticated_players", {})
    player = report_players.setdefault(uid, {
        "name": str(user_name or "Unknown"),
        "score": 0.0,
        "correct": 0,
        "wrong": 0,
        "fast_count": 0,
        "answered": 0,
        "time_taken": 0.0,
        "question_results": [],
    })
    player["name"] = str(user_name or player.get("name") or "Unknown")
    player["answered"] = int(player.get("answered", 0) or 0) + 1
    elapsed = max(0.0, float(time_spent or 0))
    player["time_taken"] = float(player.get("time_taken", 0) or 0) + elapsed

    options = list(question.get("options") or [])
    try:
        correct_index = int(question.get("correct", 0))
    except (TypeError, ValueError):
        correct_index = 0
    selected_index = int(selected_index) if selected_index is not None else -1
    is_correct = selected_index == correct_index
    selected_option = options[selected_index] if 0 <= selected_index < len(options) else ""
    correct_option = options[correct_index] if 0 <= correct_index < len(options) else ""
    player.setdefault("question_results", []).append({
        "number": int(question_index) + 1,
        "question": str(question.get("question", "")),
        "tag": str(question.get("tag", "")),
        "selected_idx": selected_index,
        "selected_option": selected_option,
        "correct_idx": correct_index,
        "correct_option": correct_option,
        "correct": is_correct,
        "seconds": round(elapsed, 2),
        "explanation": str(question.get("explanation", "")),
    })

    if is_correct:
        player["correct"] = int(player.get("correct", 0) or 0) + 1
        player["score"] = float(player.get("score", 0) or 0) + float(mark_correct)
        if speed_bonus_enabled and elapsed <= float(fast_threshold):
            player["fast_count"] = int(player.get("fast_count", 0) or 0) + 1
    else:
        player["wrong"] = int(player.get("wrong", 0) or 0) + 1
        player["score"] = float(player.get("score", 0) or 0) + float(mark_wrong)

    return True


def promote_unauthenticated_player(session, user_id):
    """Move report-only metrics into the normal player record after verification."""
    uid = str(user_id)
    report_players = session.setdefault("unauthenticated_players", {})
    report_player = report_players.pop(uid, None)
    if not report_player:
        return False

    players = session.setdefault("players", {})
    player = players.get(uid)
    if not isinstance(player, dict):
        players[uid] = report_player
        return True

    for key in ("score", "correct", "wrong", "fast_count", "answered", "time_taken"):
        player[key] = (
            float(player.get(key, 0) or 0) + float(report_player.get(key, 0) or 0)
            if key in ("score", "time_taken")
            else int(player.get(key, 0) or 0) + int(report_player.get(key, 0) or 0)
        )
    player.setdefault("question_results", [])
    player["question_results"].extend(report_player.get("question_results", []))
    if not player.get("name"):
        player["name"] = report_player.get("name") or "Unknown"
    return True


def build_live_quiz_unauthenticated_rows(participant_registry, unauthenticated_players=None, scored_players=None):
    """Return every non-member/unverifiable participant with their full report metrics."""
    participant_registry = participant_registry if isinstance(participant_registry, dict) else {}
    unauthenticated_players = unauthenticated_players if isinstance(unauthenticated_players, dict) else {}
    scored_players = scored_players if isinstance(scored_players, dict) else {}
    rows = []

    for participant_id, profile in participant_registry.items():
        uid = str(participant_id)
        if not isinstance(profile, dict):
            profile = {"name": str(profile or "")}
        if profile.get("channel_required") is not True:
            continue

        member_status = profile.get("channel_member")
        eligibility = str(profile.get("eligibility") or "")
        if member_status is False or eligibility == "not_verified":
            status = "Not subscribed"
        elif member_status is None or eligibility == "verification_unavailable":
            status = "Could not verify"
        else:
            continue

        report_player = unauthenticated_players.get(uid, {})
        scored_player = scored_players.get(uid, {})
        report_player = report_player if isinstance(report_player, dict) else {}
        scored_player = scored_player if isinstance(scored_player, dict) else {}

        def combine(key, alternate=None):
            left = report_player.get(key, 0) or 0
            right = scored_player.get(alternate or key, 0) or 0
            return left + right

        display_candidates = (
            profile.get("name"),
            report_player.get("name"),
            scored_player.get("name"),
        )
        display_name = next(
            (
                str(value).strip()
                for value in display_candidates
                if str(value or "").strip()
                and str(value).strip().casefold() not in {"channel", "unknown"}
            ),
            "",
        )
        username = str(
            profile.get("username")
            or report_player.get("username")
            or scored_player.get("username")
            or ""
        ).strip().lstrip("@")
        if not display_name:
            display_name = ("@" + username) if username else "Unknown"

        rows.append({
            "uid": uid,
            "name": display_name,
            "username": username,
            "status": status,
            "score": float(combine("score")),
            "correct": int(combine("correct")),
            "wrong": int(combine("wrong")),
            "fast": int(combine("fast_count", "fast_count")),
            "time": float(combine("time_taken", "time_taken")),
        })

    rows.sort(key=lambda row: (str(row.get("name", "")).casefold(), str(row.get("uid", ""))))
    return rows


@lru_cache(maxsize=32)
def build_whatsapp_qr_png(url, scale=4, quiet_zone=10):
    """Generate a scannable PNG QR that encodes the supplied official platform URL."""
    url = str(url or "").strip()
    if not url:
        raise ValueError("A platform URL is required.")

    from reportlab.graphics.barcode import qr
    from reportlab.graphics.shapes import Drawing, Group
    from reportlab.graphics import renderPDF
    import fitz

    widget = qr.QrCodeWidget(url)
    x1, y1, x2, y2 = widget.getBounds()
    qr_width = float(x2 - x1)
    qr_height = float(y2 - y1)
    padding = max(4, int(quiet_zone))

    group = Group()
    group.add(widget)
    group.translate(padding, padding)
    drawing = Drawing(qr_width + padding * 2, qr_height + padding * 2)
    drawing.add(group)

    pdf_data = renderPDF.drawToString(drawing)
    pdf_doc = fitz.open(stream=pdf_data, filetype="pdf")
    try:
        page = pdf_doc[0]
        pixmap = page.get_pixmap(
            matrix=fitz.Matrix(float(scale), float(scale)),
            alpha=False,
        )
        return pixmap.tobytes("png")
    finally:
        pdf_doc.close()



def append_compact_question_bank(document, questions):
    """Append a compact, readable Word question bank with fewer XML paragraphs.

    Keeping each question in one paragraph significantly reduces the number of
    DOCX XML nodes for large banks while preserving separate visual lines,
    highlighted correct answers, tags, and explanations.
    """
    from docx.shared import Pt, RGBColor

    count = 0
    for question_number, question in enumerate(questions or [], 1):
        if not isinstance(question, dict):
            continue
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(7)

        if question.get("admin_marked") is True:
            admin_run = paragraph.add_run("ADMIN ")
            admin_run.bold = True
            admin_run.font.color.rgb = RGBColor(139, 0, 0)

        heading = paragraph.add_run(f"Question {question_number}: ")
        heading.bold = True
        question_run = paragraph.add_run(
            str(question.get("question") or question.get("text") or "")
        )
        question_run.bold = True

        options = list(question.get("options") or [])
        for option_index, option in enumerate(options):
            paragraph.add_run().add_break()
            paragraph.add_run(f"{option_index + 1}. {option}")

        correct = question.get("correct", question.get("answer"))
        correct_values = correct if isinstance(correct, (list, tuple, set)) else [correct]
        correct_indices = set()
        for value in correct_values:
            if isinstance(value, str):
                normalized = value.strip()
                if len(normalized) == 1 and normalized.upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                    value = ord(normalized.upper()) - 65
            try:
                answer_index = int(value)
            except (TypeError, ValueError):
                continue
            if 0 <= answer_index < len(options):
                correct_indices.add(answer_index)

        if correct_indices:
            answer_text = ", ".join(str(options[index]) for index in sorted(correct_indices))
            paragraph.add_run().add_break()
            answer_run = paragraph.add_run(f"Correct Answer: {answer_text}")
            answer_run.bold = True
            answer_run.font.color.rgb = RGBColor(0, 100, 0)

        tag = str(question.get("tag") or "").strip()
        if tag:
            paragraph.add_run().add_break()
            tag_run = paragraph.add_run(f"Category/Tag: {tag}")
            tag_run.italic = True

        explanation = str(question.get("explanation") or "").strip()
        if explanation:
            paragraph.add_run().add_break()
            explanation_run = paragraph.add_run(f"Explanation: {explanation}")
            explanation_run.italic = True
            explanation_run.font.color.rgb = RGBColor(100, 100, 100)

        count += 1
    return count


def build_live_quiz_document_plan(report_enabled, question_bank_enabled, question_bank_format="word"):
    """Choose whether the selected question bank is combined with the quiz report.

    When both the report and question bank are enabled, the selected format
    (Word or PDF) becomes one combined report attachment sent to the channel.
    If reports are disabled, the question bank remains a standalone attachment.
    """
    report_enabled = bool(report_enabled)
    question_bank_enabled = bool(question_bank_enabled)
    output_format = str(question_bank_format or "word").strip().lower()
    if output_format not in ("word", "pdf"):
        output_format = "word"
    combined_report = report_enabled and question_bank_enabled
    return {
        "report_enabled": report_enabled,
        "question_bank_enabled": question_bank_enabled,
        "question_bank_format": output_format,
        "include_question_bank_in_report": combined_report,
        "report_destination": "channel" if combined_report else "group",
        "send_separate_question_bank": question_bank_enabled and not combined_report,
    }



def serialize_telegram_entities(entities):
    """Convert Telegram rich-text entities into JSON-safe dictionaries."""
    serialized = []
    for entity in entities or []:
        try:
            if isinstance(entity, dict):
                item = dict(entity)
            else:
                item = entity.to_dict()
            if not isinstance(item, dict) or not item.get("type"):
                continue
            # MessageEntity.to_dict() recursively converts Telegram User objects
            # into dictionaries, so the result can be stored with quiz metadata.
            serialized.append(item)
        except Exception:
            continue
    return serialized


def build_official_platform_links(whatsapp_url, telegram_group_url, telegram_channel_url):
    """Return the three official destinations used on the live-quiz report final page."""
    links = [
        ("WhatsApp Group", whatsapp_url),
        ("Telegram Group", telegram_group_url),
        ("Telegram Channel", telegram_channel_url),
    ]
    normalized = []
    missing = []
    for label, url in links:
        value = str(url or "").strip()
        if not value:
            missing.append(label)
        else:
            normalized.append({"label": label, "url": value})
    if missing:
        raise ValueError("Missing official platform URL(s): " + ", ".join(missing))
    return normalized
