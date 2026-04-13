"""
seating.py — ExamSeat
Column-wise seating arrangement:
- Fill seat-column by seat-column (left all down, then middle, then right)
- Students sorted by roll number within each exam group
- Same-exam students never share a bench
- Columns can have different bench counts; missing positions shown as None
"""

from collections import defaultdict


def _sort_key(s):
    """Sort students by roll number naturally."""
    roll = s.get("roll", "")
    # Split into alpha prefix and numeric suffix for natural sort
    alpha = ''.join(c for c in roll if c.isalpha())
    num   = ''.join(c for c in roll if c.isdigit())
    return (alpha.upper(), int(num) if num else 0)


def arrange_seating(
    students,
    halls,
    default_seats=2,
    allow_same_exam=False,
    allow_fill_same_exam=False,
    fill_count_per_bench=1,
    history=None,
):
    """
    halls format (NEW — column-based):
        { "HallA": [4, 3, 4, 3] }
        Each number = benches in that column.
        Columns can differ in length; shorter columns have None-padded slots.

    Filling order:
        For each hall → for each seat position (0..default_seats-1)
            → for each column → for each bench slot top-to-bottom
        So: col1-left all down, col2-left all down, ..., col1-middle all down, ...

    Exam separation:
        Same-exam students must not share a bench.
        We try to pair roll-order students; if two consecutive are same-exam,
        we look ahead for the nearest different-exam student to swap.
    """

    students = sorted(students.copy(), key=_sort_key)
    unseated = []
    reason   = None

    # Group by exam, sorted by roll within each group
    exam_groups = defaultdict(list)
    for s in students:
        exam_groups[s["exam"]].append(s)
    for exam in exam_groups:
        exam_groups[exam].sort(key=_sort_key)

    # We'll work with a flat pool sorted by roll, preserving exam info
    pool = students.copy()  # already sorted

    # ── Hall rotation ────────────────────────────────────────────────────────
    # history = { roll: last_hall_name }
    # We rotate each student to the NEXT hall (cyclically) from their last hall.
    # Students with no history are distributed normally.
    hall_names = list(halls.keys())
    num_halls  = len(hall_names)

    if history and num_halls > 1:
        # Build per-hall student pools based on rotation
        hall_pools = {h: [] for h in hall_names}
        no_history = []
        for s in pool:
            last = history.get(s['roll'])
            if last and last in hall_names:
                # Rotate to next hall
                idx = (hall_names.index(last) + 1) % num_halls
                hall_pools[hall_names[idx]].append(s)
            else:
                no_history.append(s)
        # Distribute students with no history evenly across halls
        for i, s in enumerate(no_history):
            hall_pools[hall_names[i % num_halls]].append(s)
    else:
        # No rotation — all students go into a shared pool (split evenly across halls)
        hall_pools = None

    def pop_compatible(bench_so_far, pool):
        """
        Pick the next student from pool who has a different exam
        from everyone already on the bench.
        Falls back to same-exam if allow_same_exam is True or no choice.
        Returns (student, new_pool) or (None, pool).
        """
        used_exams = {s["exam"] for s in bench_so_far}
        # Try to find a different-exam student (prefer earliest roll)
        for i, s in enumerate(pool):
            if s["exam"] not in used_exams:
                return s, pool[:i] + pool[i+1:]
        # All remaining are same-exam
        if pool and (allow_same_exam or not used_exams):
            return pool[0], pool[1:]
        # Forced: just take first if bench is empty
        if pool and not bench_so_far:
            return pool[0], pool[1:]
        return None, pool

    result = {}

    for hall, layout in halls.items():
        # Use per-hall pool if rotation is active, else shared pool
        if hall_pools is not None:
            pool = hall_pools[hall]
        # layout = [[bool, bool, ...], [bool, ...], ...]
        # Each sub-list is one column; True=bench exists, False=no bench
        # Support old format (list of ints)
        if layout and isinstance(layout[0], int):
            layout = [[True] * n for n in layout]

        num_cols    = len(layout)
        max_benches = max(len(col) for col in layout) if layout else 0

        # Build grid: grid[bench_slot][col] = [] (bench) or None (missing)
        grid = []
        for slot in range(max_benches):
            row = []
            for col_idx in range(num_cols):
                col = layout[col_idx]
                if slot < len(col) and col[slot]:
                    row.append([])    # bench exists, empty for now
                else:
                    row.append(None)  # no bench at this position
            grid.append(row)

        # Fill order: seat_position → column → bench_slot
        for seat_pos in range(default_seats):
            for col_idx in range(num_cols):
                for slot in range(max_benches):
                    if grid[slot][col_idx] is None:
                        continue  # no bench at this position
                    bench = grid[slot][col_idx]
                    if len(bench) <= seat_pos:
                        # Need to add seat at this position
                        student, pool = pop_compatible(bench, pool)
                        if student:
                            bench.append(student)
                        # else: seat stays empty (no more students)

        # Convert grid to result format expected by pdf_generator + frontend
        # result[hall] = list of rows
        # Each "row" here = one bench slot across all columns
        # row = [(bench_no, [students]), ...]  — None benches as (bench_no, None)
        hall_rows = []
        bench_no  = 1
        for slot in range(max_benches):
            row = []
            for col_idx in range(num_cols):
                cell = grid[slot][col_idx]
                if cell is None:
                    row.append((None, None))   # missing bench position
                else:
                    row.append((bench_no, cell))
                    bench_no += 1
            hall_rows.append(row)

        result[hall] = hall_rows

    # Any students still in pool are unseated
    unseated = pool
    if unseated:
        reason = "Insufficient bench capacity"

    # Smart fill: put unseated into completely empty benches
    if unseated:
        for hall, rows in result.items():
            for row in rows:
                for i, (bn, bench) in enumerate(row):
                    if bench is not None and len(bench) == 0 and unseated:
                        bench.append(unseated.pop(0))
            if not unseated:
                break

    if not unseated:
        reason = None

    return result, unseated, reason