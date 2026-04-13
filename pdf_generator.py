"""
pdf_generator.py — ExamSeat
Column-wise layout: each "row" in the data is one bench-slot across all columns.
None bench positions are rendered as blank/empty spaces in the grid.
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer, PageBreak
)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from datetime import datetime
import math

NAVY      = colors.HexColor('#0d1b3e')
BLUE      = colors.HexColor('#1d4ed8')
GRAY_HDR  = colors.HexColor('#f1f5f9')
GRAY_LINE = colors.HexColor('#cbd5e1')
GRAY_ALT  = colors.HexColor('#f8fafc')
INK       = colors.HexColor('#0f172a')
INK_MID   = colors.HexColor('#334155')
INK_SOFT  = colors.HexColor('#64748b')
ROSE      = colors.HexColor('#f43f5e')
ROSE_LT   = colors.HexColor('#ffe4e6')
WHITE     = colors.white
BLANK_BG  = colors.HexColor('#e2e8f0')   # colour for missing bench slots


def S(name, **kw):
    base = dict(fontName='Helvetica', fontSize=8, textColor=INK,
                leading=11, alignment=TA_CENTER)
    base.update(kw)
    return ParagraphStyle(name, **base)


# ── Page decorator ─────────────────────────────────────────────────────────────
def make_decorator(now_str):
    def decorate(canv, doc):
        W, H = A4
        canv.saveState()
        canv.setStrokeColor(BLUE)
        canv.setLineWidth(2)
        canv.line(0, H - 3*mm, W, H - 3*mm)
        canv.setFillColor(NAVY)
        canv.rect(0, 0, W, 9*mm, fill=1, stroke=0)
        canv.setFont('Helvetica-Bold', 7)
        canv.setFillColor(WHITE)
        canv.drawString(12*mm, 3.2*mm, 'ExamSeat')
        canv.setFont('Helvetica', 6.5)
        canv.setFillColor(colors.HexColor('#64748b'))
        canv.drawString(30*mm, 3.2*mm, now_str)
        canv.setFont('Helvetica-Bold', 7)
        canv.setFillColor(WHITE)
        canv.drawRightString(W - 12*mm, 3.2*mm, f'Page {doc.page}')
        canv.restoreState()
    return decorate


# ── Hall page header ───────────────────────────────────────────────────────────
def build_hall_page_header(hall_name, date_str, session_str, page_w):
    title_s = S('tit', fontSize=12, fontName='Helvetica-Bold', textColor=NAVY,
                alignment=TA_CENTER, leading=16)
    label_s = S('lbl', fontSize=7.5, fontName='Helvetica-Bold', textColor=INK_MID,
                alignment=TA_LEFT, leading=10)
    value_s = S('val', fontSize=9, fontName='Helvetica-Bold', textColor=INK,
                alignment=TA_LEFT, leading=12)
    date_s  = S('dat', fontSize=8, textColor=INK_MID, alignment=TA_CENTER, leading=11)
    sess_s  = S('ses', fontSize=8, textColor=INK_SOFT, alignment=TA_CENTER, leading=11)

    hdr = Table([
        [Paragraph('HALL NO.', label_s), Paragraph('SEATING PATTERN', title_s),
         Paragraph(date_str, date_s), Paragraph(session_str, sess_s)],
        [Paragraph(str(hall_name).upper(), value_s),
         Paragraph('', S('_')), Paragraph('', S('_')), Paragraph('', S('_'))],
    ], colWidths=[page_w*0.14, page_w*0.42, page_w*0.22, page_w*0.22])

    hdr.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), GRAY_HDR),
        ('BOX',        (0,0), (-1,-1), 0.8, GRAY_LINE),
        ('LINEBELOW',  (0,0), (-1,0),  0.5, GRAY_LINE),
        ('ROWPADDING', (0,0), (-1,0),  [4*mm, 3*mm, 4*mm, 2*mm]),
        ('ROWPADDING', (0,1), (-1,1),  [4*mm, 1*mm, 4*mm, 3*mm]),
        ('VALIGN',     (0,0), (-1,-1), 'MIDDLE'),
        ('SPAN',       (1,1), (3,1)),
    ]))
    return hdr


# ── Main seating table ─────────────────────────────────────────────────────────
def build_seating_table(rows, page_w, num_groups=None):
    """
    rows: list of bench-slot rows.
    Each row = [(bench_no, bench_list_or_None), ...]
      - bench_no=None and bench_list=None  → missing position (blank cell)
      - bench_list=[]                      → exists but empty
      - bench_list=[student,...]           → occupied

    num_groups is auto-detected from number of columns.
    """
    if not rows:
        return Spacer(1, 5*mm)

    # Detect number of columns from data
    num_cols = max(len(row) for row in rows) if rows else 1
    if num_groups is None:
        num_groups = num_cols

    # Auto-detect max students per bench
    max_per_bench = 2
    for row in rows:
        for bn, bench in row:
            if bench is not None and len(bench) > max_per_bench:
                max_per_bench = len(bench)

    has_middle   = max_per_bench >= 3
    cols_per_grp = 4 if has_middle else 3   # BENCH + 2 or 3 seat cols

    total_cols = num_groups * cols_per_grp
    unit = page_w / total_cols
    cw   = [unit] * total_cols

    fs        = 6.5 if num_groups >= 4 else 7.5
    grp_hdr   = S('gh', fontSize=fs,     fontName='Helvetica-Bold', textColor=WHITE,   alignment=TA_CENTER)
    col_hdr   = S('ch', fontSize=fs-0.5, fontName='Helvetica-Bold', textColor=INK_MID, alignment=TA_CENTER)
    bench_lbl = S('bl', fontSize=fs,     fontName='Helvetica-Bold', textColor=BLUE,    alignment=TA_CENTER)
    roll_s    = S('rs', fontSize=fs,     textColor=INK,              alignment=TA_CENTER, leading=10)
    empty_s   = S('es', fontSize=fs,     textColor=GRAY_LINE,        alignment=TA_CENTER)

    # Column labels: Col 1, Col 2, ...
    col_labels = [f'COLUMN {i+1}' for i in range(num_groups)]

    table_data = []
    ts         = []

    # ── Header row 0: column name spans ───────────────────────────────────────
    hdr0 = [''] * total_cols
    for gi in range(num_groups):
        c = gi * cols_per_grp
        hdr0[c] = Paragraph(col_labels[gi], grp_hdr)
        ts += [('BACKGROUND', (c, 0), (c + cols_per_grp - 1, 0), NAVY),
               ('SPAN',       (c, 0), (c + cols_per_grp - 1, 0))]
    table_data.append(hdr0)

    # ── Header row 1: BENCH | LEFT | [MIDDLE] | RIGHT per column ──────────────
    hdr1 = []
    for _ in range(num_groups):
        if has_middle:
            hdr1 += [Paragraph('BENCH',  col_hdr), Paragraph('LEFT',   col_hdr),
                     Paragraph('MIDDLE', col_hdr), Paragraph('RIGHT',  col_hdr)]
        else:
            hdr1 += [Paragraph('BENCH', col_hdr), Paragraph('LEFT',  col_hdr),
                     Paragraph('RIGHT', col_hdr)]
    table_data.append(hdr1)
    ts += [('BACKGROUND', (0, 1), (-1, 1), GRAY_HDR),
           ('LINEBELOW',  (0, 1), (-1, 1), 0.5, GRAY_LINE)]

    # ── One table-row per bench-slot ──────────────────────────────────────────
    for slot_idx, row in enumerate(rows):
        # Pad row to num_groups if needed
        row_padded = list(row) + [(None, None)] * (num_groups - len(row))

        pdf_row = []
        for gi in range(num_groups):
            bn, bench = row_padded[gi]

            if bench is None:
                # Missing bench position — blank cells spanning the group
                pdf_row += [Paragraph('', S('_'))] * cols_per_grp
                # Mark these cells with blank background
                c = gi * cols_per_grp
                ridx_placeholder = len(table_data)  # will be set after append
                ts.append(('_BLANK_MARKER', gi, slot_idx))  # placeholder, handled below
            else:
                lbl = Paragraph(str(bn) if bn else '', bench_lbl)
                s0  = bench[0] if len(bench) > 0 else None
                s1  = bench[1] if len(bench) > 1 else None
                s2  = bench[2] if len(bench) > 2 else None
                c0  = Paragraph(s0['roll'] if s0 else '\u2014', roll_s if s0 else empty_s)
                if has_middle:
                    c1 = Paragraph(s1['roll'] if s1 else '\u2014', roll_s if s1 else empty_s)
                    c2 = Paragraph(s2['roll'] if s2 else '\u2014', roll_s if s2 else empty_s)
                    pdf_row += [lbl, c0, c1, c2]
                else:
                    c1 = Paragraph(s1['roll'] if s1 else '\u2014', roll_s if s1 else empty_s)
                    pdf_row += [lbl, c0, c1]

        ridx = len(table_data)
        bg = GRAY_ALT if slot_idx % 2 == 0 else WHITE
        ts.append(('BACKGROUND', (0, ridx), (-1, ridx), bg))

        # Now apply blank background for None positions in this row
        for gi in range(num_groups):
            bn, bench = row_padded[gi]
            if bench is None:
                c = gi * cols_per_grp
                ts.append(('BACKGROUND', (c, ridx), (c + cols_per_grp - 1, ridx), BLANK_BG))
                ts.append(('SPAN',       (c, ridx), (c + cols_per_grp - 1, ridx)))

        table_data.append(pdf_row)

    # Remove placeholder markers
    ts = [t for t in ts if not (isinstance(t, tuple) and len(t) > 0 and t[0] == '_BLANK_MARKER')]

    # ── Global styles ─────────────────────────────────────────────────────────
    ts += [
        ('GRID',       (0, 0), (-1, -1), 0.3, GRAY_LINE),
        ('BOX',        (0, 0), (-1, -1), 0.8, GRAY_LINE),
        ('VALIGN',     (0, 0), (-1, -1), 'MIDDLE'),
        ('ROWPADDING', (0, 0), (-1,  1), [1.5*mm, 2.5*mm, 1.5*mm, 2.5*mm]),
        ('ROWPADDING', (0, 2), (-1, -1), [1.5*mm, 2*mm,   1.5*mm, 2*mm  ]),
    ]
    # Thick vertical separators between columns
    for gi in range(num_groups - 1):
        sep = gi * cols_per_grp + cols_per_grp - 1
        ts.append(('LINEAFTER', (sep, 0), (sep, -1), 1.5, NAVY))

    tbl = Table(table_data, colWidths=cw, repeatRows=2)
    tbl.setStyle(TableStyle(ts))
    return tbl


# ── Exam summary table ─────────────────────────────────────────────────────────
def build_summary_table(rows, col_w):
    counts = {}
    for row in rows:
        for bn, bench in row:
            if bench is None:
                continue
            for s in bench:
                key = (s.get('dept', ''), s.get('exam', ''))
                counts[key] = counts.get(key, 0) + 1
    if not counts:
        return None

    hdr_s = S('sh', fontSize=7.5, fontName='Helvetica-Bold', textColor=WHITE, alignment=TA_CENTER)
    val_s = S('sv', fontSize=7.5, textColor=INK, alignment=TA_CENTER)
    data  = [[Paragraph(h, hdr_s) for h in ['CLASS', 'COURSE', 'COUNT']]]
    for (dept, exam), cnt in counts.items():
        data.append([Paragraph(dept or '—', val_s),
                     Paragraph(exam or '—', val_s),
                     Paragraph(str(cnt),    val_s)])

    cw  = [col_w*0.35, col_w*0.45, col_w*0.20]
    tbl = Table(data, colWidths=cw)
    tbl.setStyle(TableStyle([
        ('BACKGROUND',     (0,0), (-1,0), NAVY),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [GRAY_ALT, WHITE]),
        ('BOX',            (0,0), (-1,-1), 0.8, GRAY_LINE),
        ('GRID',           (0,0), (-1,-1), 0.3, GRAY_LINE),
        ('ROWPADDING',     (0,0), (-1,-1), [3*mm, 2*mm, 3*mm, 2*mm]),
        ('VALIGN',         (0,0), (-1,-1), 'MIDDLE'),
    ]))
    return tbl


# ── Unseated section ───────────────────────────────────────────────────────────
def build_unseated_section(unseated, reason, page_w):
    story = [Spacer(1, 5*mm)]
    story.append(Paragraph('&#9888;  UNSEATED STUDENTS',
        S('ut', fontSize=11, fontName='Helvetica-Bold', textColor=ROSE,
          alignment=TA_CENTER, spaceAfter=2*mm)))
    if reason:
        story.append(Paragraph(f'Reason: {reason}',
            S('rsn', fontSize=8.5, textColor=INK_SOFT, alignment=TA_CENTER, spaceAfter=3*mm)))

    hdr_s = S('uh', fontName='Helvetica-Bold', textColor=WHITE)
    bdy_s = S('ub', textColor=INK_MID)
    data  = [[Paragraph(h, hdr_s) for h in ['#', 'Roll', 'Name', 'Dept', 'Exam']]]
    for i, s in enumerate(unseated, 1):
        data.append([Paragraph(str(i), bdy_s),
                     Paragraph(s.get('roll',''), bdy_s),
                     Paragraph(s.get('name',''), bdy_s),
                     Paragraph(s.get('dept',''), bdy_s),
                     Paragraph(s.get('exam',''), bdy_s)])
    rest = (page_w - 10*mm - 28*mm) / 3
    tbl  = Table(data, colWidths=[10*mm, 28*mm, rest, rest, rest])
    tbl.setStyle(TableStyle([
        ('BACKGROUND',     (0,0), (-1,0), ROSE),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [ROSE_LT, WHITE]),
        ('BOX',            (0,0), (-1,-1), 0.6, ROSE),
        ('GRID',           (0,0), (-1,-1), 0.3, colors.HexColor('#fecdd3')),
        ('ROWPADDING',     (0,0), (-1,-1), [2*mm, 2.5*mm, 2*mm, 2.5*mm]),
        ('VALIGN',         (0,0), (-1,-1), 'MIDDLE'),
        ('ALIGN',          (0,0), (-1,-1), 'CENTER'),
    ]))
    story.append(tbl)
    return story


# ── Main entry point ───────────────────────────────────────────────────────────
def generate_pdf(data, filename, exam_date=None, session=None, exam_time=None):
    if not isinstance(data, (tuple, list)) or len(data) != 3:
        raise ValueError("data must be a 3-tuple: (seating, unseated, reason)")
    seating, unseated, reason = data

    now     = datetime.now()
    now_str = now.strftime('%d %b %Y  \u2022  %I:%M %p')

    # Exam date string
    if exam_date:
        from datetime import datetime as dt
        try:
            d = dt.strptime(exam_date, '%Y-%m-%d')
            date_str = d.strftime('%d/%m/%Y')
        except:
            date_str = exam_date
    else:
        date_str = now.strftime('%d/%m/%Y')

    # Session string: e.g. "Forenoon (FN)  10:00 AM" or "Afternoon (AN)"
    session_label = 'Forenoon (FN)' if session == 'FN' else 'Afternoon (AN)'
    if exam_time:
        try:
            from datetime import datetime as dt
            t = dt.strptime(exam_time, '%H:%M')
            session_label += '  ' + t.strftime('%I:%M %p')
        except:
            session_label += '  ' + exam_time
    session = session_label

    doc = SimpleDocTemplate(filename, pagesize=A4,
        rightMargin=10*mm, leftMargin=10*mm,
        topMargin=12*mm,   bottomMargin=14*mm)
    page_w = A4[0] - doc.leftMargin - doc.rightMargin
    story  = []

    for hall_idx, (hall, rows) in enumerate(seating.items()):
        # Detect num_groups from data
        num_groups = max(len(row) for row in rows) if rows else 1

        story.append(build_hall_page_header(hall, date_str, session, page_w))
        story.append(Spacer(1, 3*mm))
        story.append(Paragraph(
            'SEATING PLAN FACING THE WHITE BOARD  \u2191',
            S('dir', fontSize=8, fontName='Helvetica-Bold', textColor=INK_SOFT,
              alignment=TA_CENTER, spaceAfter=2*mm)))
        story.append(Spacer(1, 2*mm))
        story.append(build_seating_table(rows, page_w, num_groups=num_groups))
        story.append(Spacer(1, 5*mm))

        summary = build_summary_table(rows, page_w * 0.5)
        if summary:
            wrapper = Table([[Paragraph('', S('_')), summary]],
                            colWidths=[page_w*0.5, page_w*0.5])
            wrapper.setStyle(TableStyle([
                ('VALIGN',        (0,0), (-1,-1), 'TOP'),
                ('LEFTPADDING',   (0,0), (-1,-1), 0),
                ('RIGHTPADDING',  (0,0), (-1,-1), 0),
                ('TOPPADDING',    (0,0), (-1,-1), 0),
                ('BOTTOMPADDING', (0,0), (-1,-1), 0),
            ]))
            story.append(wrapper)

        if hall_idx < len(seating) - 1:
            story.append(PageBreak())

    if unseated:
        story.append(PageBreak())
        story.extend(build_unseated_section(unseated, reason, page_w))

    decorator = make_decorator(now_str)
    try:
        doc.build(story, onFirstPage=decorator, onLaterPages=decorator)
    except Exception as e:
        import os
        if os.path.exists(filename):
            os.remove(filename)
        raise RuntimeError(f"PDF generation failed: {e}") from e

    print(f"\u2705 PDF generated: {filename}")
    return filename