"""Pure helpers for building live-quiz report and leaderboard rows."""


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
    settings["footer"] = "Conducted by Horticulture Master"
    return settings
