"""ReportLab PDF builder for live quiz reports and attached question banks."""
from __future__ import annotations

import os
from io import BytesIO
from xml.sax.saxutils import escape

from live_quiz_reporting import build_whatsapp_qr_png


def _office_font_names():
    """Register Calibri where available, or the metrically compatible Carlito font."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    candidates = [
        (
            "/usr/share/fonts/truetype/msttcorefonts/Calibri.ttf",
            "/usr/share/fonts/truetype/msttcorefonts/Calibri_Bold.ttf",
        ),
        (
            "/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf",
            "/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf",
        ),
        (
            "/usr/share/fonts/truetype/croscore/Carlito-Regular.ttf",
            "/usr/share/fonts/truetype/croscore/Carlito-Bold.ttf",
        ),
        (
            "/usr/local/share/fonts/Calibri.ttf",
            "/usr/local/share/fonts/Calibri_Bold.ttf",
        ),
        (
            os.path.join(os.path.dirname(__file__), "assets", "fonts", "Calibri.ttf"),
            os.path.join(os.path.dirname(__file__), "assets", "fonts", "Calibri_Bold.ttf"),
        ),
    ]
    for regular_path, bold_path in candidates:
        if not os.path.isfile(regular_path):
            continue
        try:
            if "HMPCalibri" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont("HMPCalibri", regular_path))
            if os.path.isfile(bold_path) and "HMPCalibri-Bold" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont("HMPCalibri-Bold", bold_path))
                pdfmetrics.registerFontFamily(
                    "HMPCalibri",
                    normal="HMPCalibri",
                    bold="HMPCalibri-Bold",
                    italic="HMPCalibri",
                    boldItalic="HMPCalibri-Bold",
                )
            return "HMPCalibri", "HMPCalibri-Bold" if os.path.isfile(bold_path) else "HMPCalibri"
        except Exception:
            continue
    return "Helvetica", "Helvetica-Bold"


def _format_time(seconds):
    try:
        seconds = max(0.0, float(seconds or 0))
    except (TypeError, ValueError):
        seconds = 0.0
    if seconds < 60:
        return f"{seconds:.1f}s"
    minutes = int(seconds // 60)
    remaining = seconds % 60
    return f"{minutes}m" if remaining == 0 else f"{minutes}m {remaining:.1f}s"


def _answer_indices(question):
    correct = question.get("correct", question.get("answer"))
    if isinstance(correct, str) and len(correct.strip()) == 1 and correct.strip().upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        correct = ord(correct.strip().upper()) - 65
    values = correct if isinstance(correct, (list, tuple, set)) else [correct]
    output = set()
    for value in values:
        try:
            index = int(value)
        except (TypeError, ValueError):
            continue
        if 0 <= index < len(question.get("options") or []):
            output.add(index)
    return output


def sync_create_pdf_report(
    quiz,
    session_questions,
    ranking,
    unauthenticated=None,
    logo_path=None,
    team_branding_path=None,
    platform_links=None,
    include_question_bank=True,
    question_signature_path=None,
    prime_member_uids=None,
):
    """Create one PDF containing the live report card, optional QBank and direct platform links."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
            PageBreak, Table, TableStyle, KeepTogether,
        )
        from reportlab.pdfbase import pdfmetrics
        from datetime import datetime

        try:
            from zoneinfo import ZoneInfo
            now = datetime.now(ZoneInfo("Asia/Kolkata"))
        except Exception:
            now = datetime.now()
        regular_font, bold_font = _office_font_names()
        page_width, page_height = A4
        margin = 0.58 * inch
        output = BytesIO()
        document = SimpleDocTemplate(
            output,
            pagesize=A4,
            leftMargin=margin,
            rightMargin=margin,
            topMargin=0.62 * inch,
            bottomMargin=0.62 * inch,
            title="Horticulture Master Quiz Report",
            author="Horticulture Master Team",
        )
        green = colors.HexColor("#006400")
        pale_green = colors.HexColor("#EAF2EA")
        light_gray = colors.HexColor("#F4F6F4")
        body_color = colors.HexColor("#202020")
        styles = getSampleStyleSheet()
        normal_size = 9.5
        title_style = ParagraphStyle(
            "HMPPdfTitle", parent=styles["Title"], fontName=bold_font,
            fontSize=22, leading=27, textColor=green,
            alignment=TA_CENTER, spaceAfter=8,
        )
        banner_style = ParagraphStyle(
            "HMPPdfBanner", parent=styles["Heading2"], fontName=bold_font,
            fontSize=13, leading=16, textColor=colors.white,
            alignment=TA_CENTER,
        )
        section_style = ParagraphStyle(
            "HMPPdfSection", parent=styles["Heading2"], fontName=bold_font,
            fontSize=15, leading=18, textColor=green,
            spaceBefore=9, spaceAfter=7,
        )
        qbank_heading_style = ParagraphStyle(
            "HMPQuestionBankHeading", parent=styles["Title"], fontName=bold_font,
            fontSize=21, leading=25, textColor=green,
            alignment=TA_CENTER, spaceAfter=11,
        )
        body_style = ParagraphStyle(
            "HMPPdfBody", parent=styles["BodyText"], fontName=regular_font,
            fontSize=normal_size, leading=normal_size * 1.35,
            textColor=body_color, spaceAfter=4,
        )
        small_style = ParagraphStyle(
            "HMPPdfSmall", parent=body_style, fontSize=8.2, leading=10,
        )
        question_style = ParagraphStyle(
            "HMPPdfQuestion", parent=body_style, fontName=bold_font,
            fontSize=10.2, leading=13.5, spaceBefore=8, spaceAfter=5,
        )
        option_style = ParagraphStyle(
            "HMPPdfOption", parent=body_style, leftIndent=14,
            fontSize=9.5, leading=13, spaceAfter=3,
        )
        explanation_style = ParagraphStyle(
            "HMPPdfExplanation", parent=body_style, leftIndent=12,
            textColor=colors.HexColor("#555555"), fontSize=9,
            leading=12, spaceBefore=3, spaceAfter=6,
        )
        table_header_style = ParagraphStyle(
            "HMPPdfTableHeader", parent=body_style, fontName=bold_font,
            fontSize=8, leading=9.5, textColor=colors.white, alignment=TA_CENTER,
        )
        table_cell_style = ParagraphStyle(
            "HMPPdfTableCell", parent=body_style, fontSize=7.5,
            leading=9, alignment=TA_CENTER, spaceAfter=0,
        )
        matching_head_style = ParagraphStyle(
            "HMPPdfMatchingHead", parent=body_style, fontName=bold_font,
            textColor=green, fontSize=9.5, leading=12,
        )

        ranking = list(ranking or [])
        unauthenticated = list(unauthenticated or [])
        questions = list(session_questions or [])
        prime_member_uids = {str(uid) for uid in (prime_member_uids or [])}
        total_participants = len(ranking) + len(unauthenticated)
        total_questions = max(1, len(questions))
        category = str(quiz.get("subject") or quiz.get("category") or "Uncategorized")
        topic = str(quiz.get("topic") or quiz.get("title") or "General")
        topic = topic.strip() or "General"
        category = category.strip() or "Uncategorized"

        story = []
        if logo_path and os.path.isfile(logo_path):
            logo = RLImage(logo_path, width=1.65 * inch, height=1.65 * inch, kind="proportional")
            logo.hAlign = "CENTER"
            story.extend([logo, Spacer(1, 5)])
        story.append(Paragraph("Horticulture Master", title_style))

        banner = Table([[Paragraph("FULL QUIZ REPORT CARD", banner_style)]], colWidths=[document.width])
        banner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), green),
            ("BOX", (0, 0), (-1, -1), 0.6, green),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.extend([banner, Spacer(1, 10)])

        metadata = [
            [Paragraph("<b>Category</b>", body_style), Paragraph(escape(category), body_style),
             Paragraph("<b>Topic</b>", body_style), Paragraph(escape(topic), body_style)],
            [Paragraph("<b>Total Questions</b>", body_style), Paragraph(str(len(questions)), body_style),
             Paragraph("<b>Quiz Mode</b>", body_style), Paragraph("Live Quiz", body_style)],
            [Paragraph("<b>Date</b>", body_style), Paragraph(now.strftime("%d %b %Y"), body_style),
             Paragraph("<b>Time</b>", body_style), Paragraph(now.strftime("%I:%M %p"), body_style)],
            [Paragraph("<b>Timer / Q</b>", body_style), Paragraph(f"{quiz.get('timer', 30)} Seconds", body_style),
             Paragraph("<b>Marking</b>", body_style),
             Paragraph(f"+{float(quiz.get('mark_correct', 4)):g} / {float(quiz.get('mark_wrong', -1)):g}", body_style)],
            [Paragraph("<b>Total Participants</b>", body_style), Paragraph(str(total_participants), body_style),
             Paragraph("<b>Authenticated</b>", body_style), Paragraph(str(len(ranking)), body_style)],
            [Paragraph("<b>Unauthenticated</b>", body_style), Paragraph(str(len(unauthenticated)), body_style),
             Paragraph("<b>Fast Answer</b>", body_style), Paragraph("Within 5 seconds", body_style)],
        ]
        meta_table = Table(
            metadata,
            colWidths=[1.05 * inch, 2.1 * inch, 1.0 * inch, document.width - 4.15 * inch],
            hAlign="LEFT",
        )
        meta_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), pale_green),
            ("BACKGROUND", (2, 0), (2, -1), pale_green),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C7D2C7")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.extend([meta_table, Spacer(1, 12), Paragraph("LEADERBOARD", section_style)])

        leaderboard_headers = ["Rank", "Name", "Score", "Correct", "Wrong", "Fast", "Time", "Accuracy"]
        leaderboard_data = [[Paragraph(f"<b>{escape(x)}</b>", table_header_style) for x in leaderboard_headers]]
        for rank, player in enumerate(ranking, 1):
            is_admin_row = player.get("is_admin") is True
            correct = int(player.get("correct", 0) or 0)
            percent = round(correct / total_questions * 100, 1)
            player_name = "ADMIN" if is_admin_row else escape(str(player.get("name") or "Unknown"))
            if str(player.get("uid") or "") in prime_member_uids:
                name_cell = Paragraph(
                    f"<font color='#176B45'><b>{player_name}</b></font><br/>"
                    "<font size='6.5' color='#A87900'><b>PRIME MEMBER</b></font>",
                    table_cell_style,
                )
            else:
                name_cell = Paragraph(player_name, table_cell_style)
            leaderboard_data.append([
                Paragraph("—" if is_admin_row else str(rank), table_cell_style),
                name_cell,
                Paragraph("—" if is_admin_row else f"<b>{float(player.get('score', 0) or 0):g}</b>", table_cell_style),
                Paragraph("—" if is_admin_row else str(correct), table_cell_style),
                Paragraph("—" if is_admin_row else str(int(player.get("wrong", 0) or 0)), table_cell_style),
                Paragraph("—" if is_admin_row else str(int(player.get("fast", 0) or 0)), table_cell_style),
                Paragraph("—" if is_admin_row else _format_time(player.get("time", 0)), table_cell_style),
                Paragraph("—" if is_admin_row else f"{percent:g}%", table_cell_style),
            ])
        col_widths = [0.38 * inch, 1.42 * inch, 0.58 * inch, 0.59 * inch, 0.53 * inch, 0.48 * inch, 0.68 * inch, document.width - 4.66 * inch]
        leaderboard = Table(leaderboard_data, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
        leaderboard_styles = [
            ("BACKGROUND", (0, 0), (-1, 0), green),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B7C5B7")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_gray]),
        ]
        medal_shades = {1: "#FEF9E7", 2: "#F2F4F4", 3: "#FDF2E9"}
        for rank, shade in medal_shades.items():
            if rank <= len(ranking) and ranking[rank - 1].get("is_admin") is not True:
                leaderboard_styles.append(
                    ("BACKGROUND", (0, rank), (-1, rank), colors.HexColor(shade))
                )
        leaderboard.setStyle(TableStyle(leaderboard_styles))
        story.append(leaderboard)

        if unauthenticated:
            story.extend([Spacer(1, 10), Paragraph("UNAUTHENTICATED MEMBERS", section_style)])
            story.append(Paragraph(
                "These participants are listed separately and are not included in the authenticated leaderboard.",
                small_style,
            ))
            guest_data = [[Paragraph(f"<b>{escape(x)}</b>", table_header_style)
                           for x in ["No.", "Name", "Score", "Correct", "Wrong", "Fast", "Time", "Status"]]]
            for number, person in enumerate(unauthenticated, 1):
                guest_data.append([
                    Paragraph(str(number), table_cell_style),
                    Paragraph(escape(str(person.get("name") or "Unknown")), table_cell_style),
                    Paragraph(f"{float(person.get('score', 0) or 0):g}", table_cell_style),
                    Paragraph(str(int(person.get("correct", 0) or 0)), table_cell_style),
                    Paragraph(str(int(person.get("wrong", 0) or 0)), table_cell_style),
                    Paragraph(str(int(person.get("fast", 0) or 0)), table_cell_style),
                    Paragraph(_format_time(person.get("time", 0)), table_cell_style),
                    Paragraph(escape(str(person.get("status") or "")), table_cell_style),
                ])
            guest_table = Table(guest_data, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
            guest_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#8A5A00")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D4C3A6")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FBF7F0")]),
            ]))
            story.append(guest_table)

        scores = [float(row.get("score", 0) or 0) for row in ranking + unauthenticated]
        highest = max(scores) if scores else 0
        average = sum(scores) / len(scores) if scores else 0
        story.extend([
            Spacer(1, 10),
            Paragraph("SUMMARY", section_style),
            Paragraph(
                f"Total Participants: {total_participants} &nbsp;&nbsp; "
                f"Authenticated: {len(ranking)} &nbsp;&nbsp; "
                f"Unauthenticated: {len(unauthenticated)}<br/>"
                f"Total Questions: {len(questions)} &nbsp;&nbsp; "
                f"Highest Score: {highest:g} &nbsp;&nbsp; Average Score: {average:.2f}",
                body_style,
            ),
        ])

        if include_question_bank:
            story.append(PageBreak())
            story.append(Paragraph("Horticulture Master Question Bank", qbank_heading_style))
            story.append(Paragraph(
                f"<b>Category:</b> {escape(category)} &nbsp;&nbsp; "
                f"<b>Topic:</b> {escape(topic)} &nbsp;&nbsp; "
                f"<b>Total Questions:</b> {len(questions)}",
                body_style,
            ))
            story.append(Spacer(1, 8))
            try:
                from question_studio import extract_matching_structure
            except Exception:
                extract_matching_structure = None

            for number, question in enumerate(questions, 1):
                if not isinstance(question, dict):
                    continue
                question_text = str(question.get("question") or question.get("text") or "")
                matching_rows = question.get("matching_rows") or []
                matching = None
                if not matching_rows and extract_matching_structure:
                    try:
                        matching = extract_matching_structure(question_text)
                    except Exception:
                        matching = None
                    if matching and matching.get("matching_rows"):
                        question_text = str(matching.get("question") or question_text)
                        matching_rows = matching.get("matching_rows") or []

                admin_label = (
                    "<font color='#8B0000'><b>ADMIN</b></font> &nbsp; "
                    if question.get("admin_marked") is True else ""
                )
                block = [Paragraph(
                    f"{admin_label}Q{number}. {escape(question_text).replace(chr(10), '<br/>')}",
                    question_style,
                )]
                if question.get("tag"):
                    block.append(Paragraph(f"<b>Tag:</b> {escape(str(question.get('tag')))}", small_style))
                if question.get("source_question_id"):
                    block.append(Paragraph(f"<b>Question ID:</b> {escape(str(question.get('source_question_id')))}", small_style))

                if matching_rows:
                    list1_title = question.get("list1_title") or (matching or {}).get("list1_title") or "List I"
                    list2_title = question.get("list2_title") or (matching or {}).get("list2_title") or "List II"
                    matching_data = [[
                        Paragraph(escape(str(list1_title)), matching_head_style),
                        Paragraph(escape(str(list2_title)), matching_head_style),
                    ]]
                    for row_index, row in enumerate(matching_rows):
                        row = row if isinstance(row, dict) else {}
                        left_marker = str(row.get("left_marker") or chr(65 + row_index))
                        right_marker = str(row.get("right_marker") or (row_index + 1))
                        left_text = str(row.get("left") or row.get("list1") or "")
                        right_text = str(row.get("right") or row.get("list2") or "")
                        matching_data.append([
                            Paragraph(escape(left_marker + ". " + left_text), body_style),
                            Paragraph(escape(right_marker + ". " + right_text), body_style),
                        ])
                    matching_table = Table(
                        matching_data,
                        colWidths=[document.width * 0.5, document.width * 0.5],
                        repeatRows=1,
                    )
                    matching_table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), pale_green),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#A8B9A8")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 7),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ]))
                    block.extend([matching_table, Spacer(1, 5)])

                correct_indices = _answer_indices(question)
                for index, option in enumerate(question.get("options") or []):
                    label = f"{chr(65 + index)}) {escape(str(option))}"
                    if index in correct_indices:
                        label = f"<font color='#008000'><b>{label} ✓</b></font>"
                    block.append(Paragraph(label, option_style))
                explanation = str(question.get("explanation") or "").strip()
                if explanation and explanation != "No explanation provided.":
                    block.append(Paragraph(
                        f"<i>Explanation: {escape(explanation).replace(chr(10), '<br/>')}</i>",
                        explanation_style,
                    ))
                block.append(Spacer(1, 6))
                story.append(KeepTogether(block))


        if include_question_bank and question_signature_path and os.path.isfile(question_signature_path):
            signature_image = RLImage(
                question_signature_path,
                width=1.7 * inch,
                height=0.61 * inch,
                kind="proportional",
            )
            signature_image.hAlign = "RIGHT"
            story.append(KeepTogether([Spacer(1, 0.15 * inch), signature_image]))

        story.append(PageBreak())
        if team_branding_path and os.path.isfile(team_branding_path):
            branding = RLImage(team_branding_path, width=2.0 * inch, height=2.0 * inch, kind="proportional")
            branding.hAlign = "CENTER"
            story.extend([branding, Spacer(1, 8)])
        join_title_style = ParagraphStyle(
            "HMPJoinTitle", parent=section_style,
            alignment=TA_CENTER, fontSize=17, leading=20,
            spaceBefore=4, spaceAfter=8,
        )
        story.append(Paragraph("JOIN OFFICIAL PLATFORM", join_title_style))
        story.append(Paragraph(
            "Scan the QR code or tap it in this PDF to open the official group or channel link.",
            ParagraphStyle(
                "HMPJoinNote", parent=body_style, alignment=TA_CENTER,
                fontSize=9, leading=12, spaceAfter=12,
            ),
        ))

        links = list(platform_links or [])
        qr_cells = []
        class ClickableQR(RLImage):
            def __init__(self, image_bytes, target_url, size):
                super().__init__(BytesIO(image_bytes), width=size, height=size, kind="proportional")
                self.target_url = target_url
                self.hAlign = "CENTER"

            def draw(self):
                RLImage.draw(self)
                self.canv.linkURL(
                    self.target_url,
                    (0, 0, self.drawWidth, self.drawHeight),
                    relative=1,
                    thickness=0,
                )

        for link in links:
            url = str(link.get("url") or "").strip()
            label = str(link.get("label") or "Official Link")
            if not url:
                continue
            try:
                qr_png = build_whatsapp_qr_png(url)
                qr_image = ClickableQR(qr_png, url, 1.22 * inch)
                link_caption = Paragraph(
                    f"<link href='{escape(url)}' color='#006400'><b>{escape(label)}</b></link>",
                    ParagraphStyle(
                        "HMPQRLabel", parent=body_style,
                        alignment=TA_CENTER, fontSize=8.5, leading=10.5,
                    ),
                )
                qr_cells.append([qr_image, Spacer(1, 4), link_caption])
            except Exception:
                qr_cells.append([Paragraph(
                    f"<link href='{escape(url)}' color='#006400'><b>{escape(label)}</b></link>",
                    ParagraphStyle("HMPQRFallback", parent=body_style, alignment=TA_CENTER),
                )])

        if qr_cells:
            qr_table = Table(
                [[cell for cell in qr_cells]],
                colWidths=[document.width / len(qr_cells)] * len(qr_cells),
                hAlign="CENTER",
            )
            qr_table.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(qr_table)


        def decorate_page(canvas, page_document):
            canvas.saveState()
            canvas.setFillColor(green)
            canvas.setFont(regular_font, 8)
            canvas.drawString(margin, 0.35 * inch, "Conducted by Horticulture Master Team")
            canvas.setFillColor(colors.HexColor("#555555"))
            canvas.drawRightString(page_width - margin, 0.35 * inch, str(page_document.page))
            canvas.restoreState()

        document.build(story, onFirstPage=decorate_page, onLaterPages=decorate_page)
        output.seek(0)
        return output
    except Exception:
        return None
