const resultsBody = document.getElementById('resultsBody');
const resultsTable = document.getElementById('resultsTable');
const emptyState = document.getElementById('emptyState');
const searchInput = document.getElementById('searchInput');
const modalRoot = document.getElementById('modalRoot');
const toastEl = document.getElementById('toast');

function toast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.add('show');
  setTimeout(() => toastEl.classList.remove('show'), 2600);
}

function mask(value) {
  const s = String(value);
  if (s.length <= 4) return '••••';
  return '••••' + s.slice(-4);
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

function lockIcon() {
  return `<svg class="lock-icon" width="12" height="12" viewBox="0 0 24 24" fill="none">
    <rect x="4" y="11" width="16" height="10" rx="1.5" fill="currentColor"/>
    <path d="M7 11V7a5 5 0 0110 0v4" stroke="currentColor" stroke-width="2" fill="none"/>
  </svg>`;
}

function encField(id, value) {
  return `<span class="enc-field" data-value="${escapeAttr(value)}" data-revealed="false" id="${id}">
    ${lockIcon()}
    <span class="text">${mask(value)}</span>
    <button type="button" class="reveal-btn" onclick="toggleReveal('${id}')">Reveal</button>
  </span>`;
}

function escapeAttr(v) {
  return String(v).replace(/"/g, '&quot;');
}
function escapeHtml(v) {
  return String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

window.toggleReveal = function (id) {
  const el = document.getElementById(id);
  const revealed = el.dataset.revealed === 'true';
  el.dataset.revealed = (!revealed).toString();
  el.classList.toggle('revealed', !revealed);
  el.querySelector('.text').textContent = !revealed ? el.dataset.value : mask(el.dataset.value);
  el.querySelector('.reveal-btn').textContent = !revealed ? 'Hide' : 'Reveal';
};

// ------------------------------------------------------------- search ----

async function runSearch() {
  const q = searchInput.value.trim();
  const rows = await api(`/api/students?q=${encodeURIComponent(q)}`);
  if (!rows.length) {
    resultsTable.hidden = true;
    emptyState.hidden = false;
    emptyState.textContent = q ? 'No matching students.' : 'Search for a student to view their record.';
    return;
  }
  emptyState.hidden = true;
  resultsTable.hidden = false;
  resultsBody.innerHTML = rows.map(r => `
    <tr class="row-clickable" onclick="openStudent(${r.id})">
      <td>${escapeHtml(r.last_name)}, ${escapeHtml(r.first_name)}</td>
      <td>${escapeHtml(r.email)}</td>
      <td>${escapeHtml(r.major || '—')}</td>
    </tr>
  `).join('');
}

document.getElementById('searchBtn').addEventListener('click', runSearch);
searchInput.addEventListener('keydown', e => { if (e.key === 'Enter') runSearch(); });
runSearch(); // show all on load (empty query)

// -------------------------------------------------------- student modal --

function closeModal() { modalRoot.innerHTML = ''; }

async function openStudent(id) {
  const [student, transcript, courses] = await Promise.all([
    api(`/api/students/${id}`),
    api(`/api/students/${id}/transcript`),
    api(`/api/courses`),
  ]);
  renderStudentModal(student, transcript, courses);
}

function renderStudentModal(s, transcript, courses) {
  const courseOptions = courses.map(c => `<option value="${c.id}">${escapeHtml(c.code)} — ${escapeHtml(c.title)}</option>`).join('');

  modalRoot.innerHTML = `
    <div class="modal-overlay" onclick="if(event.target===this) closeModal()">
      <div class="modal">
        <div class="modal-header">
          <h2>${escapeHtml(s.first_name)} ${escapeHtml(s.last_name)}</h2>
          <button class="modal-close" onclick="closeModal()">&times;</button>
        </div>

        <div class="card" style="box-shadow:none;border:1px solid var(--border);padding:0;margin-bottom:16px;">
        </div>

        <form id="editForm">
          <div class="grid-2">
            <div class="data-row">
              <label for="f_first">First name</label>
              <input id="f_first" value="${escapeAttr(s.first_name)}">
            </div>
            <div class="data-row">
              <label for="f_last">Last name</label>
              <input id="f_last" value="${escapeAttr(s.last_name)}">
            </div>
            <div class="data-row">
              <label for="f_email">Email</label>
              <input id="f_email" value="${escapeAttr(s.email)}">
            </div>
            <div class="data-row">
              <label for="f_major">Major</label>
              <input id="f_major" value="${escapeAttr(s.major || '')}">
            </div>
            <div class="data-row">
              <label for="f_nid">National ID</label>
              ${encField('nidField', s.national_id)}
              <input id="f_nid" style="margin-top:6px" placeholder="Leave blank to keep unchanged" value="">
            </div>
            <div class="data-row">
              <label for="f_aid">Financial aid amount</label>
              ${encField('aidField', s.financial_aid_amount)}
              <input id="f_aid" style="margin-top:6px" placeholder="Leave blank to keep unchanged" value="">
            </div>
          </div>
          <div id="editError" class="field-error" hidden></div>
          <div style="margin-top:18px;display:flex;gap:10px;">
            <button type="submit" class="btn-add">Save changes</button>
          </div>
        </form>

        <div class="card" style="margin-top:24px;">
          <h2>Transcript</h2>
          <table class="transcript" id="transcriptTable">
            <thead><tr><th>Term</th><th>Course</th><th>Credits</th><th>Grade</th></tr></thead>
            <tbody>
              ${transcript.map((t, i) => `
                <tr>
                  <td>${escapeHtml(t.term)}</td>
                  <td>${escapeHtml(t.code)} — ${escapeHtml(t.title)}</td>
                  <td>${t.credits}</td>
                  <td><span class="grade-chip" data-value="${escapeAttr(t.grade)}" data-revealed="false" id="grade_${i}" onclick="toggleReveal('grade_${i}')">${lockIcon()}<span class="text">${mask(t.grade)}</span></span></td>
                </tr>
              `).join('') || `<tr><td colspan="4" style="color:var(--text-muted)">No transcript entries yet.</td></tr>`}
            </tbody>
          </table>

          <form id="gradeForm" style="margin-top:18px;display:flex;gap:8px;align-items:flex-end;flex-wrap:wrap;">
            <div class="data-row" style="flex:2;min-width:180px;">
              <label for="g_course">Course</label>
              <select id="g_course" style="width:100%;padding:8px 10px;border:1px solid var(--border);border-radius:3px;">${courseOptions}</select>
            </div>
            <div class="data-row" style="flex:1;min-width:110px;">
              <label for="g_term">Term</label>
              <input id="g_term" placeholder="Fall 2026">
            </div>
            <div class="data-row" style="flex:1;min-width:90px;">
              <label for="g_grade">Grade</label>
              <input id="g_grade" placeholder="A-">
            </div>
            <button type="submit" class="btn-secondary">Add grade</button>
          </form>
        </div>
      </div>
    </div>
  `;

  document.getElementById('editForm').addEventListener('submit', async e => {
    e.preventDefault();
    const errEl = document.getElementById('editError');
    errEl.hidden = true;
    const payload = {
      first_name: document.getElementById('f_first').value,
      last_name: document.getElementById('f_last').value,
      email: document.getElementById('f_email').value,
      major: document.getElementById('f_major').value,
    };
    const nid = document.getElementById('f_nid').value.trim();
    const aid = document.getElementById('f_aid').value.trim();
    if (nid) payload.national_id = nid;
    if (aid) payload.financial_aid_amount = aid;

    try {
      await api(`/api/students/${s.id}`, { method: 'PUT', body: JSON.stringify(payload) });
      toast('Record updated.');
      closeModal();
      runSearch();
    } catch (err) {
      errEl.textContent = err.message;
      errEl.hidden = false;
    }
  });

  document.getElementById('gradeForm').addEventListener('submit', async e => {
    e.preventDefault();
    try {
      await api(`/api/students/${s.id}/grades`, {
        method: 'POST',
        body: JSON.stringify({
          course_id: document.getElementById('g_course').value,
          term: document.getElementById('g_term').value,
          grade: document.getElementById('g_grade').value,
        }),
      });
      toast('Grade added.');
      const [, newTranscript] = await Promise.all([Promise.resolve(), api(`/api/students/${s.id}/transcript`)]);
      renderStudentModal(s, newTranscript, courses);
    } catch (err) {
      toast(err.message);
    }
  });
}
window.openStudent = openStudent;
window.closeModal = closeModal;

// --------------------------------------------------------- add student ---

document.getElementById('addBtn').addEventListener('click', () => {
  modalRoot.innerHTML = `
    <div class="modal-overlay" onclick="if(event.target===this) closeModal()">
      <div class="modal">
        <div class="modal-header">
          <h2>Add student</h2>
          <button class="modal-close" onclick="closeModal()">&times;</button>
        </div>
        <form id="addForm">
          <div class="grid-2">
            <div class="data-row"><label>First name</label><input id="a_first" required></div>
            <div class="data-row"><label>Last name</label><input id="a_last" required></div>
            <div class="data-row"><label>Email</label><input id="a_email" type="email" required></div>
            <div class="data-row"><label>Major</label><input id="a_major"></div>
            <div class="data-row"><label>National ID</label><input id="a_nid" required></div>
            <div class="data-row"><label>Financial aid amount</label><input id="a_aid" required></div>
          </div>
          <div id="addError" class="field-error" hidden></div>
          <div style="margin-top:18px;">
            <button type="submit" class="btn-add">Create record</button>
          </div>
        </form>
      </div>
    </div>
  `;
  document.getElementById('addForm').addEventListener('submit', async e => {
    e.preventDefault();
    const errEl = document.getElementById('addError');
    errEl.hidden = true;
    try {
      await api('/api/students', {
        method: 'POST',
        body: JSON.stringify({
          first_name: document.getElementById('a_first').value,
          last_name: document.getElementById('a_last').value,
          email: document.getElementById('a_email').value,
          major: document.getElementById('a_major').value,
          national_id: document.getElementById('a_nid').value,
          financial_aid_amount: document.getElementById('a_aid').value,
        }),
      });
      toast('Student created.');
      closeModal();
      runSearch();
    } catch (err) {
      errEl.textContent = err.message;
      errEl.hidden = false;
    }
  });
});
