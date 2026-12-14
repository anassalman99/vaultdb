function mask(value) {
  const s = String(value);
  if (s.length <= 4) return '••••';
  return '••••' + s.slice(-4);
}

function lockIcon() {
  return `<svg class="lock-icon" width="12" height="12" viewBox="0 0 24 24" fill="none">
    <rect x="4" y="11" width="16" height="10" rx="1.5" fill="currentColor"/>
    <path d="M7 11V7a5 5 0 0110 0v4" stroke="currentColor" stroke-width="2" fill="none"/>
  </svg>`;
}

function encField(id, value) {
  return `<span class="enc-field" data-value="${String(value).replace(/"/g, '&quot;')}" data-revealed="false" id="${id}">
    ${lockIcon()}
    <span class="text">${mask(value)}</span>
    <button type="button" class="reveal-btn" onclick="toggleReveal('${id}')">Reveal</button>
  </span>`;
}

window.toggleReveal = function (id) {
  const el = document.getElementById(id);
  const revealed = el.dataset.revealed === 'true';
  el.dataset.revealed = (!revealed).toString();
  el.classList.toggle('revealed', !revealed);
  el.querySelector('.text').textContent = !revealed ? el.dataset.value : mask(el.dataset.value);
  el.querySelector('.reveal-btn').textContent = !revealed ? 'Hide' : 'Reveal';
};

function escapeHtml(v) {
  return String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

async function load() {
  const wrap = document.getElementById('profileWrap');
  try {
    const me = await (await fetch('/api/me')).json();
    const student = await (await fetch(`/api/students/${me.student_id}`)).json();
    const transcript = await (await fetch(`/api/students/${me.student_id}/transcript`)).json();

    wrap.innerHTML = `
      <div class="card">
        <h2>${escapeHtml(student.first_name)} ${escapeHtml(student.last_name)}</h2>
        <div class="grid-2">
          <div class="data-row"><label>Email</label><div class="value">${escapeHtml(student.email)}</div></div>
          <div class="data-row"><label>Major</label><div class="value">${escapeHtml(student.major || '—')}</div></div>
          <div class="data-row"><label>National ID</label>${encField('nidField', student.national_id)}</div>
          <div class="data-row"><label>Financial aid amount</label>${encField('aidField', student.financial_aid_amount)}</div>
        </div>
      </div>

      <div class="card">
        <h2>Transcript</h2>
        <table class="transcript">
          <thead><tr><th>Term</th><th>Course</th><th>Credits</th><th>Grade</th></tr></thead>
          <tbody>
            ${transcript.map((t, i) => `
              <tr>
                <td>${escapeHtml(t.term)}</td>
                <td>${escapeHtml(t.code)} — ${escapeHtml(t.title)}</td>
                <td>${t.credits}</td>
                <td><span class="grade-chip" data-value="${String(t.grade).replace(/"/g, '&quot;')}" data-revealed="false" id="grade_${i}" onclick="toggleReveal('grade_${i}')">${lockIcon()}<span class="text">${mask(t.grade)}</span></span></td>
              </tr>
            `).join('') || `<tr><td colspan="4" style="color:var(--text-muted)">No transcript entries yet.</td></tr>`}
          </tbody>
        </table>
      </div>
    `;
  } catch (err) {
    wrap.innerHTML = `<div class="card">Could not load your profile. Please try signing in again.</div>`;
  }
}

load();
