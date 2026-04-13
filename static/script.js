let students = [];
let halls = [];
let editingStudentRoll = null;

// ============================================================
// SIDEBAR / NAVIGATION
// ============================================================
function showSection(name, btn) {
    document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    document.getElementById('section-' + name).classList.add('active');
    btn.classList.add('active');
    const titles = {
        students: 'Students <span>Management</span>',
        halls:    'Halls <span>Configuration</span>',
        seating:  'Seating <span>Arrangement</span>'
    };
    document.getElementById('topbarTitle').innerHTML = titles[name];
    closeSidebar();
}

function toggleSidebar() {
    document.getElementById('sidebar').classList.toggle('open');
    document.getElementById('overlay').classList.toggle('show');
}

function closeSidebar() {
    document.getElementById('sidebar').classList.remove('open');
    document.getElementById('overlay').classList.remove('show');
}

// ============================================================
// TOAST NOTIFICATIONS
// ============================================================
function showToast(msg, type = 'success') {
    const stack = document.getElementById('toastStack');
    const icons = {
        success: `<svg width="11" height="11" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"/></svg>`,
        error:   `<svg width="11" height="11" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M6 18L18 6M6 6l12 12"/></svg>`,
        warning: `<svg width="11" height="11" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M12 9v4m0 4h.01"/></svg>`
    };
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <div class="toast-icon">${icons[type] || icons.success}</div>
        <span class="toast-msg">${msg}</span>
        <button class="toast-close" onclick="dismissToast(this.parentElement)">✕</button>
    `;
    stack.appendChild(toast);
    setTimeout(() => dismissToast(toast), 4000);
}

function dismissToast(toast) {
    if (!toast || !toast.parentElement) return;
    toast.classList.add('leaving');
    setTimeout(() => toast.remove(), 220);
}

function showNotification(msg, type = 'success') {
    showToast(msg, type);
}

// ============================================================
// CONFIRM MODAL
// ============================================================
let _confirmCallback = null;

function showConfirm(title, message, okLabel = 'Delete', callback) {
    _confirmCallback = callback;
    document.getElementById('confirmTitle').textContent = title;
    document.getElementById('confirmMessage').textContent = message;
    const okBtn = document.getElementById('confirmOkBtn');
    okBtn.textContent = okLabel;
    okBtn.onclick = confirmOk;
    document.getElementById('confirmModal').classList.add('show');
}

function closeConfirm() {
    document.getElementById('confirmModal').classList.remove('show');
    _confirmCallback = null;
}

function confirmOk() {
    const cb = _confirmCallback;
    closeConfirm();
    if (cb) cb();
}

// ============================================================
// STATS
// ============================================================
function updateStats() {
    document.getElementById('statTotal').textContent = students.length;
    document.getElementById('statExams').textContent = new Set(students.map(s => s.exam).filter(Boolean)).size;
    document.getElementById('statDepts').textContent = new Set(students.map(s => s.dept).filter(Boolean)).size;
    document.getElementById('navBadgeStudents').textContent = students.length;
}

function updateHallBadge() {
    document.getElementById('navBadgeHalls').textContent = halls.length;
}

// ============================================================
// FIELD VALIDATION
// ============================================================
function setFieldError(fieldId, hasError) {
    const fg = document.getElementById('fg-' + fieldId);
    if (!fg) return;
    fg.classList.toggle('has-error', hasError);
}

function clearErrors() {
    ['roll', 'name'].forEach(id => setFieldError(id, false));
}

// ============================================================
// LOAD STUDENTS
// ============================================================
async function loadStudents() {
    try {
        const res = await fetch('/get_students');
        students = await res.json();
        displayStudents(students);
        updateStats();
    } catch (err) {
        console.error(err);
        showToast('Failed to load students', 'error');
    }
}

// ============================================================
// DISPLAY STUDENTS
// ============================================================
function displayStudents(list) {
    const tbody = document.getElementById('studentsTbody');
    tbody.innerHTML = '';

    if (!list.length) {
        document.getElementById('noStudentData').style.display = 'block';
        return;
    }
    document.getElementById('noStudentData').style.display = 'none';

    list.forEach((s, i) => {
        const tr = document.createElement('tr');
        tr.style.animationDelay = `${i * 0.03}s`;
        tr.innerHTML = `
            <td><span class="badge badge-blue">${s.roll || ''}</span></td>
            <td style="font-weight:600;color:var(--ink-800)">${s.name || ''}</td>
            <td style="color:var(--ink-500)">${s.dept || '—'}</td>
            <td>${s.exam ? `<span class="badge badge-green">${s.exam}</span>` : '<span style="color:var(--ink-300)">—</span>'}</td>
            <td>
                <div style="display:flex;gap:6px;">
                    <button class="btn btn-sm btn-secondary" onclick="editStudent('${s.roll}')">
                        <svg width="12" height="12" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/></svg>
                        Edit
                    </button>
                    <button class="btn btn-sm btn-danger" onclick="askDeleteStudent('${s.roll}')">
                        <svg width="12" height="12" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
                        Delete
                    </button>
                </div>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

// ============================================================
// FILTER TABLE
// ============================================================
function filterTable() {
    const q = document.getElementById('studentSearch').value.toLowerCase().trim();
    const filtered = q ? students.filter(s =>
        (s.roll && s.roll.toLowerCase().includes(q)) ||
        (s.name && s.name.toLowerCase().includes(q)) ||
        (s.dept && s.dept.toLowerCase().includes(q)) ||
        (s.exam && s.exam.toLowerCase().includes(q))
    ) : students;
    displayStudents(filtered);
}

function searchStudents() {
    const q = document.getElementById('globalSearch').value.toLowerCase().trim();
    // Switch to Students section so results are visible
    const studentNavItem = document.querySelector('.nav-item[onclick*="students"]');
    if (studentNavItem) showSection('students', studentNavItem);
    document.getElementById('studentSearch').value = q;
    filterTable();
}

// ============================================================
// ADD STUDENT
// ============================================================
async function addStudent() {
    clearErrors();
    const roll = document.getElementById('roll').value.trim();
    const name = document.getElementById('name').value.trim();
    const dept = document.getElementById('dept').value.trim();
    const exam = document.getElementById('exam').value.trim();

    let valid = true;
    if (!roll) { setFieldError('roll', true); valid = false; }
    if (!name) { setFieldError('name', true); valid = false; }
    if (!valid) return;

    if (students.find(s => s.roll === roll)) {
        setFieldError('roll', true);
        showToast('A student with this roll number already exists!', 'error');
        return;
    }

    const btn = document.getElementById('addBtn');
    btn.innerHTML = '<span class="spinner"></span> Adding…';
    btn.disabled = true;

    try {
        const res = await fetch('/add_student', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ roll, name, dept, exam })
        });
        const data = await res.json();
        if (data.error) {
            showToast(data.error, 'error');
            return;
        }
        showToast(`Student "${name}" added successfully!`);
        await loadStudents();
        resetStudentForm();
    } catch {
        showToast('Server error while adding student', 'error');
    } finally {
        btn.innerHTML = '<svg width="14" height="14" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M12 4v16m8-8H4"/></svg> Add Student';
        btn.disabled = false;
    }
}

// ============================================================
// EDIT / SAVE STUDENT
// ============================================================
function editStudent(roll) {
    const s = students.find(x => x.roll === roll);
    if (!s) return;
    editingStudentRoll = roll;
    document.getElementById('roll').value = s.roll;
    document.getElementById('name').value = s.name;
    document.getElementById('dept').value = s.dept || '';
    document.getElementById('exam').value = s.exam || '';
    document.getElementById('saveBtn').style.display = 'inline-flex';
    document.getElementById('cancelBtn').style.display = 'inline-flex';
    document.getElementById('addBtn').style.display = 'none';
    document.getElementById('formTitle').textContent = 'Edit Student';
    const sub = document.querySelector('.card-subtitle');
    if (sub) sub.textContent = `Editing roll: ${roll}`;
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

async function saveStudent() {
    clearErrors();
    if (!editingStudentRoll) return;
    const roll = document.getElementById('roll').value.trim();
    const name = document.getElementById('name').value.trim();
    const dept = document.getElementById('dept').value.trim();
    const exam = document.getElementById('exam').value.trim();

    let valid = true;
    if (!roll) { setFieldError('roll', true); valid = false; }
    if (!name) { setFieldError('name', true); valid = false; }
    if (!valid) return;

    if (roll !== editingStudentRoll && students.find(s => s.roll === roll)) {
        setFieldError('roll', true);
        showToast('Another student with this roll already exists!', 'error');
        return;
    }

    const btn = document.getElementById('saveBtn');
    btn.innerHTML = '<span class="spinner"></span> Saving…';
    btn.disabled = true;

    try {
        const res = await fetch(`/edit_student/${editingStudentRoll}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ roll, name, dept, exam })
        });
        const data = await res.json();
        if (data.error) { showToast(data.error, 'error'); return; }
        showToast('Student updated successfully!');
        await loadStudents();
        resetStudentForm();
    } catch {
        showToast('Server error while saving', 'error');
    } finally {
        btn.innerHTML = '<svg width="14" height="14" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/></svg> Save Changes';
        btn.disabled = false;
    }
}

function cancelEdit() { resetStudentForm(); }

function resetStudentForm() {
    clearErrors();
    editingStudentRoll = null;
    document.getElementById('roll').value = '';
    document.getElementById('name').value = '';
    document.getElementById('dept').value = '';
    document.getElementById('exam').value = '';
    document.getElementById('saveBtn').style.display = 'none';
    document.getElementById('cancelBtn').style.display = 'none';
    document.getElementById('addBtn').style.display = 'inline-flex';
    document.getElementById('formTitle').textContent = 'Add New Student';
    const sub = document.querySelector('.card-subtitle');
    if (sub) sub.textContent = 'Fill in the fields below to register a student';
}

// ============================================================
// DELETE STUDENT
// ============================================================
function askDeleteStudent(roll) {
    showConfirm(
        'Delete Student',
        `Are you sure you want to remove student "${roll}"? This cannot be undone.`,
        'Delete',
        () => deleteStudent(roll)
    );
}

async function deleteStudent(roll) {
    try {
        const res = await fetch(`/delete_student/${roll}`, { method: 'POST' });
        const data = await res.json();
        if (!res.ok || data.error) {
            showToast(data.error || 'Delete failed', 'error');
            return;
        }
        showToast(`Student "${roll}" deleted successfully!`);
        await loadStudents();
    } catch {
        showToast('Failed to delete student', 'error');
    }
}

// ============================================================
// DELETE ALL
// ============================================================
function askDeleteAll(type) {
    if (type === 'students') {
        showConfirm('Delete All Students',
            'This will permanently remove every student from the database. This action cannot be undone.',
            'Delete All', deleteAllStudents);
    } else {
        showConfirm('Delete All Halls',
            'This will permanently remove every hall configuration. This action cannot be undone.',
            'Delete All', deleteAllHalls);
    }
}

async function deleteAllStudents() {
    try {
        const res = await fetch('/delete_all_students', { method: 'POST' });
        const data = await res.json();
        if (!res.ok || data.error) { showToast(data.error || 'Delete failed', 'error'); return; }
        showToast('All students deleted successfully!');
        await loadStudents();
    } catch { showToast('Failed to delete all students', 'error'); }
}

async function deleteAllHalls() {
    try {
        const res = await fetch('/delete_all_halls', { method: 'POST' });
        const data = await res.json();
        if (!res.ok || data.error) { showToast(data.error || 'Delete failed', 'error'); return; }
        showToast('All halls deleted successfully!');
        await loadHalls();
    } catch { showToast('Failed to delete all halls', 'error'); }
}

// ============================================================
// EXCEL UPLOAD
// ============================================================
async function loadExcel() {
    const input = document.getElementById('excelFile');
    if (!input.files.length) return;
    const fname = input.files[0].name;
    const statusEl = document.getElementById('uploadFileName');
    const progressWrap = document.getElementById('uploadProgress');
    const progressBar = document.getElementById('uploadProgressBar');

    statusEl.style.display = 'block';
    statusEl.textContent = `Uploading ${fname}…`;
    progressWrap.style.display = 'block';

    let pct = 0;
    const ticker = setInterval(() => {
        pct = Math.min(pct + Math.random() * 15, 85);
        progressBar.style.width = pct + '%';
    }, 150);

    const formData = new FormData();
    formData.append('file', input.files[0]);

    try {
        const res = await fetch('/upload_excel', { method: 'POST', body: formData });
        const data = await res.json();
        clearInterval(ticker);
        progressBar.style.width = '100%';

        if (data.error) {
            showToast(data.error, 'error');
            statusEl.textContent = '✗ Upload failed';
            statusEl.style.color = 'var(--rose)';
        } else {
            showToast(`${data.message} · Skipped: ${data.skipped_rows}`);
            statusEl.textContent = `✓ ${fname} — uploaded successfully`;
            statusEl.style.color = 'var(--emerald)';
            await loadStudents();
            input.value = '';
        }

        setTimeout(() => {
            progressWrap.style.display = 'none';
            progressBar.style.width = '0%';
        }, 1500);
    } catch {
        clearInterval(ticker);
        showToast('Upload failed. Please try again.', 'error');
        progressWrap.style.display = 'none';
    }
}

// ============================================================
// LOAD HALLS
// ============================================================
async function loadHalls() {
    try {
        const res = await fetch('/get_halls');
        halls = await res.json();
        displayHalls(halls);
        updateHallBadge();
    } catch (err) {
        console.error(err);
    }
}

// ============================================================
// HALL FORM — ROWS × COLUMNS MATRIX
// ============================================================

function generateBenchMatrix() {
    const numCols = parseInt(document.getElementById('numColumns').value);
    const numRows = parseInt(document.getElementById('numRows').value);
    if (!numCols || numCols < 1 || !numRows || numRows < 1) {
        document.getElementById('benchGridSection').style.display = 'none';
        return;
    }

    // Preserve existing state before redrawing
    const existing = collectMatrixState();

    const container = document.getElementById('benchMatrix');
    container.innerHTML = '';

    // Build table
    const table = document.createElement('table');
    table.className = 'bench-matrix';

    // Header row: col labels
    const thead = document.createElement('thead');
    const hdrRow = document.createElement('tr');
    // empty corner cell
    const corner = document.createElement('th');
    hdrRow.appendChild(corner);
    for (let c = 0; c < numCols; c++) {
        const th = document.createElement('th');
        th.textContent = `Col ${c + 1}`;
        hdrRow.appendChild(th);
    }
    thead.appendChild(hdrRow);
    table.appendChild(thead);

    // Body rows
    const tbody = document.createElement('tbody');
    for (let r = 0; r < numRows; r++) {
        const tr = document.createElement('tr');

        // Row label
        const rowLbl = document.createElement('th');
        rowLbl.className = 'row-header';
        rowLbl.textContent = `Row ${r + 1}`;
        tr.appendChild(rowLbl);

        for (let c = 0; c < numCols; c++) {
            const td = document.createElement('td');
            const key = `${r}-${c}`;
            const isChecked = existing[key] !== undefined ? existing[key] : true;

            const cell = document.createElement('div');
            cell.className = 'bench-cell' + (isChecked ? '' : ' unchecked');
            cell.dataset.row = r;
            cell.dataset.col = c;
            cell.innerHTML = `
                <input type="checkbox" id="bm-${r}-${c}" ${isChecked ? 'checked' : ''}>
                <label class="bench-cell-label" for="bm-${r}-${c}">R${r+1}C${c+1}</label>
            `;
            cell.addEventListener('click', function(e) {
                const cb = this.querySelector('input[type="checkbox"]');
                if (e.target !== cb) cb.checked = !cb.checked;
                this.classList.toggle('unchecked', !cb.checked);
            });

            td.appendChild(cell);
            tr.appendChild(td);
        }
        tbody.appendChild(tr);
    }
    table.appendChild(tbody);
    container.appendChild(table);
    document.getElementById('benchGridSection').style.display = 'block';
}

// Returns { "row-col": true/false } from current matrix
function collectMatrixState() {
    const state = {};
    document.querySelectorAll('.bench-cell').forEach(cell => {
        const r = cell.dataset.row;
        const c = cell.dataset.col;
        const cb = cell.querySelector('input[type="checkbox"]');
        if (r !== undefined && c !== undefined && cb) {
            state[`${r}-${c}`] = cb.checked;
        }
    });
    return state;
}

function checkAllBenches() {
    document.querySelectorAll('.bench-cell').forEach(cell => {
        cell.querySelector('input[type="checkbox"]').checked = true;
        cell.classList.remove('unchecked');
    });
}

function uncheckAllBenches() {
    document.querySelectorAll('.bench-cell').forEach(cell => {
        cell.querySelector('input[type="checkbox"]').checked = false;
        cell.classList.add('unchecked');
    });
}

// Collect layout: array of columns, each column = array of booleans (one per row)
// layout[col][row] = true/false
function collectHallLayout() {
    const numCols = parseInt(document.getElementById('numColumns').value);
    const numRows = parseInt(document.getElementById('numRows').value);

    if (!numCols || numCols < 1 || !numRows || numRows < 1) {
        showToast('Enter valid columns and rows', 'error'); return null;
    }
    const cells = document.querySelectorAll('.bench-cell');
    if (!cells.length) {
        showToast('Please wait for the grid to generate', 'error'); return null;
    }

    // layout[col] = [row0, row1, row2, ...]
    const layout = [];
    for (let c = 0; c < numCols; c++) {
        const col = [];
        for (let r = 0; r < numRows; r++) {
            const cb = document.getElementById(`bm-${r}-${c}`);
            col.push(cb ? cb.checked : true);
        }
        layout.push(col);
    }
    return layout;
}

async function addHall() {
    const hallName = document.getElementById('hallName').value.trim();
    const layout = collectHallLayout();
    if (!hallName) { showToast('Enter a hall name', 'error'); return; }
    if (!layout) return;
    if (halls.find(h => h.hall_name === hallName)) {
        showToast('A hall with this name already exists!', 'error'); return;
    }
    try {
        const res = await fetch('/configure_halls', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ [hallName]: layout })
        });
        await res.json();
        showToast(`Hall "${hallName}" added!`);
        await loadHalls();
        resetHallForm();
    } catch {
        showToast('Failed to add hall', 'error');
    }
}

async function updateHall() {
    const hallName = document.getElementById('hallName').value.trim();
    const layout = collectHallLayout();
    if (!hallName) { showToast('Enter a hall name', 'error'); return; }
    if (!layout) return;
    try {
        const res = await fetch(`/edit_hall/${hallName}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ layout })
        });
        await res.json();
        showToast(`Hall "${hallName}" updated!`);
        await loadHalls();
        resetHallForm();
    } catch {
        showToast('Failed to update hall', 'error');
    }
}

function editHall(hallName) {
    const hall = halls.find(h => h.hall_name === hallName);
    if (!hall) return;

    const layout = hall.layout; // [[bool,...], ...]
    const numCols = layout.length;
    const numRows = Math.max(...layout.map(col => col.length));

    document.getElementById('hallName').value = hall.hall_name;
    document.getElementById('numColumns').value = numCols;
    document.getElementById('numRows').value = numRows;

    // Generate matrix, then apply saved state
    generateBenchMatrix();
    setTimeout(() => {
        layout.forEach((col, c) => {
            col.forEach((exists, r) => {
                const cb = document.getElementById(`bm-${r}-${c}`);
                const cell = cb ? cb.closest('.bench-cell') : null;
                if (cb && cell) {
                    cb.checked = exists;
                    cell.classList.toggle('unchecked', !exists);
                }
            });
        });
    }, 50);

    showSection('halls', document.querySelectorAll('.nav-item')[1]);
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

async function deleteHall(hallName) {
    showConfirm('Delete Hall',
        `Remove "${hallName}" permanently? All configurations will be lost.`,
        'Delete',
        async () => {
            try {
                const res = await fetch(`/delete_hall/${hallName}`, { method: 'POST' });
                const data = await res.json();
                if (!res.ok || data.error) { showToast(data.error || 'Delete failed', 'error'); return; }
                showToast(`Hall "${hallName}" deleted!`);
                await loadHalls();
            } catch { showToast('Failed to delete hall', 'error'); }
        }
    );
}

function resetHallForm() {
    document.getElementById('hallName').value = '';
    document.getElementById('numColumns').value = '';
    document.getElementById('numRows').value = '';
    document.getElementById('benchMatrix').innerHTML = '';
    document.getElementById('benchGridSection').style.display = 'none';
}

function displayHalls(list) {
    halls = list;
    const tbody = document.querySelector('#hallsTable tbody');
    tbody.innerHTML = '';
    const noData = document.getElementById('noHallData');
    if (!list.length) { noData.style.display = 'block'; return; }
    noData.style.display = 'none';

    list.forEach(h => {
        const totalBenches = h.layout.reduce((sum, col) => sum + col.filter(Boolean).length, 0);
        const numRows = Math.max(...h.layout.map(col => col.length));
        tbody.innerHTML += `
            <tr>
                <td style="font-weight:700;color:var(--ink-800)">${h.hall_name}</td>
                <td><span class="badge badge-gray">${h.columns} cols × ${numRows} rows</span></td>
                <td style="font-family:'Geist Mono',monospace;font-size:12px;color:var(--ink-500)">
                    ${h.layout.map((col, i) => `C${i+1}:${col.filter(Boolean).length}`).join(', ')}
                </td>
                <td><span class="badge badge-blue">${totalBenches} benches</span></td>
                <td>
                    <div style="display:flex;gap:6px;">
                        <button class="btn btn-sm btn-secondary" onclick="editHall('${h.hall_name}')">
                            <svg width="12" height="12" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/></svg>
                            Edit
                        </button>
                        <button class="btn btn-sm btn-danger" onclick="deleteHall('${h.hall_name}')">
                            <svg width="12" height="12" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
                            Delete
                        </button>
                    </div>
                </td>
            </tr>
        `;
    });
}

// Collect layout: array of columns, each column = array of booleans (one per row)

// ============================================================
// ARRANGE SEATING
// ============================================================
async function arrangeSeating() {
    const btn = document.getElementById('arrangeBtn');
    btn.innerHTML = '<span class="spinner"></span> Arranging…';
    btn.disabled = true;
    document.getElementById('seatingEmptyState').style.display = 'none';

    try {
        const defaultSeats = parseInt(document.getElementById('defaultSeats').value);
        const allowSameExam = document.getElementById('allowSameExam').checked;
        const allowFillSameExam = document.getElementById('allowFillSameExam').checked;
        const fillCount = parseInt(document.getElementById('fillCount').value);

        const res = await fetch('/arrange', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                default_seats: defaultSeats,
                allow_same_exam: allowSameExam,
                allow_fill_same_exam: allowFillSameExam,
                fill_count_per_bench: fillCount
            })
        });
        const data = await res.json();

        if (!res.ok) {
            showToast(data.error || 'Error arranging seating', 'error');
            document.getElementById('seatingEmptyState').style.display = '';
            return;
        }

        displaySeating(data.data);

        if (data.unseated && data.unseated.length > 0) {
            showToast(`⚠ ${data.unseated.length} student(s) could not be seated`, 'warning');
        } else {
            let total = 0;
            Object.values(data.data).forEach(rows =>
                rows.forEach(row => row.forEach(([bn, bench]) => {
                    if (bench) total += bench.length;
                }))
            );
            showToast(`${total} students seated across ${Object.keys(data.data).length} hall(s)`);
        }
    } catch (err) {
        showToast('Server error. Please try again.', 'error');
        document.getElementById('seatingEmptyState').style.display = '';
    } finally {
        btn.innerHTML = '<svg width="14" height="14" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16"/></svg> Generate Seating';
        btn.disabled = false;
    }
}

// ============================================================
// DISPLAY SEATING
// ============================================================
function displaySeating(data) {
    const container = document.getElementById('seatingResult');
    container.innerHTML = '';

    let totalStudents = 0, totalBenches = 0, occupiedBenches = 0;
    Object.values(data).forEach(rows => {
        rows.forEach(row => {
            row.forEach(([bn, bench]) => {
                if (bench === null) return; // missing position
                totalBenches++;
                if (bench.length > 0) { occupiedBenches++; totalStudents += bench.length; }
            });
        });
    });

    const summary = document.createElement('div');
    summary.className = 'seating-summary';
    summary.innerHTML = `
        <div class="summary-item">
            <div class="summary-dot" style="background:var(--accent)"></div>
            <strong>${totalStudents}</strong>&nbsp;students seated
        </div>
        <div class="summary-item">
            <div class="summary-dot" style="background:var(--emerald)"></div>
            <strong>${occupiedBenches}</strong>&nbsp;/&nbsp;${totalBenches} benches used
        </div>
        <div class="summary-item">
            <div class="summary-dot" style="background:var(--amber)"></div>
            <strong>${Object.keys(data).length}</strong>&nbsp;hall(s)
        </div>
    `;
    container.appendChild(summary);

    const grid = document.createElement('div');
    grid.className = 'seating-grid';

    for (const hall in data) {
        const rows = data[hall];
        const numCols = rows.length > 0 ? rows[0].length : 0;
        const hallBenches   = rows.reduce((sum, row) => sum + row.filter(([bn, b]) => b !== null).length, 0);
        const hallOccupied  = rows.reduce((sum, row) => sum + row.filter(([bn, b]) => b !== null && b.length > 0).length, 0);

        const card = document.createElement('div');
        card.className = 'hall-card';
        card.innerHTML = `
            <div class="hall-card-header">
                <div class="hall-card-header-icon">
                    <svg width="14" height="14" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16"/></svg>
                </div>
                <span class="hall-card-title">Hall ${hall}</span>
                <span class="hall-card-meta">${hallOccupied}/${hallBenches} benches · ${numCols} cols</span>
            </div>
            <div class="hall-card-body"></div>
        `;
        const body = card.querySelector('.hall-card-body');

        // Show column-wise layout
        rows.forEach((row, slotIdx) => {
            const rowBlock = document.createElement('div');
            rowBlock.className = 'row-block';
            rowBlock.innerHTML = `<div class="row-label">Bench Slot ${slotIdx + 1}</div><div class="bench-list"></div>`;
            const benchList = rowBlock.querySelector('.bench-list');

            row.forEach(([benchNo, bench]) => {
                const item = document.createElement('div');
                if (bench === null) {
                    // Missing bench position
                    item.className = 'bench-item missing';
                    item.innerHTML = `<span class="bench-num">—</span><span class="bench-students" style="color:var(--ink-300);font-style:italic;font-size:11px;">No bench</span>`;
                } else if (bench.length === 0) {
                    item.className = 'bench-item empty';
                    item.innerHTML = `<span class="bench-num">${benchNo}</span><span class="bench-students" style="color:var(--ink-400);font-style:italic;font-size:11px;">Empty</span>`;
                } else {
                    item.className = 'bench-item';
                    const chips = bench.map(s =>
                        `<span class="student-chip">${s.roll}<span class="student-chip-exam"> ${s.exam}</span></span>`
                    ).join('');
                    item.innerHTML = `<span class="bench-num">${benchNo}</span><div class="bench-students">${chips}</div>`;
                }
                benchList.appendChild(item);
            });
            body.appendChild(rowBlock);
        });

        grid.appendChild(card);
    }
    container.appendChild(grid);
}

// ============================================================
// PDF
// ============================================================
function generatePDF() {
    // Set today's date as default
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('examDate').value = today;
    document.getElementById('examTime').value = '';
    document.querySelector('input[name="examSession"][value="FN"]').checked = true;
    document.getElementById('examInfoModal').classList.add('show');
}

function closeExamInfoModal() {
    document.getElementById('examInfoModal').classList.remove('show');
}

async function confirmGeneratePDF() {
    const examDate = document.getElementById('examDate').value;
    const examTime = document.getElementById('examTime').value;
    const session  = document.querySelector('input[name="examSession"]:checked').value;

    if (!examDate) { showToast('Please enter the exam date', 'error'); return; }

    closeExamInfoModal();
    showToast('Generating PDF…', 'success');

    // Pass exam info as query params
    const params = new URLSearchParams({ exam_date: examDate, session, exam_time: examTime });
    window.location.href = '/generate_pdf?' + params.toString();
}

// ============================================================
// INIT
// ============================================================
window.onload = async () => {
    await loadStudents();
    await loadHalls();
};