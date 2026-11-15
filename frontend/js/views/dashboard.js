// CareNexa Dashboard View — matches reference UI design exactly
import { api } from '../api.js';
import { state } from '../state.js';

export async function renderDashboard(container) {
  container.innerHTML = '<div style="padding:40px 0; text-align:center; color:#6b6b6b; font-size:14px;">Loading…</div>';

  try {
    const summary = await api.getDashboardSummary(state.selectedSeniorId);
    const role = summary.current_user?.role || 'SENIOR';

    if (role === 'SENIOR') {
      renderSeniorView(container, summary);
    } else if (role === 'FAMILY') {
      renderFamilyView(container, summary);
    } else if (role === 'CAREGIVER' || role === 'DOCTOR') {
      renderCaregiverView(container, summary, role);
    } else if (role === 'ADMIN') {
      renderAdminView(container, summary);
    } else {
      renderFamilyView(container, summary);
    }
  } catch (err) {
    container.innerHTML = `<div class="card" style="color:#b91c1c; font-size:14px;">Failed to load: ${err.message}</div>`;
  }
}

/* ─────────────────────────────────────────────────────────
   SENIOR VIEW
───────────────────────────────────────────────────────── */
function renderSeniorView(container, summary) {
  const { current_user, today_doses, recent_activities, active_emergency_sos } = summary;
  const firstName = (current_user.full_name || '').split(' ')[0];
  const greeting = getGreeting(firstName);

  const dailyTasks = getDefaultDailyTasks(today_doses);
  const activityHtml = buildActivityList(recent_activities);
  const alertHtml = active_emergency_sos ? buildAlertBox(active_emergency_sos) : '';

  container.innerHTML = `
    <div class="senior-dashboard">
      ${alertHtml}

      <section class="card senior-greeting-card">
        <h2 class="patient-name-heading">${current_user.full_name}</h2>
        <p class="patient-meta-line">
          ${current_user.age ? current_user.age + ' years' : ''}
          ${current_user.location ? ' · ' + current_user.location : ''}
        </p>
        <p class="patient-greeting">${greeting}</p>
      </section>

      <div class="grid-2 senior-dashboard-grid">
        <section class="card">
          <h3 class="card-section-title">Medicines today</h3>
          ${buildMedRows(today_doses, true)}
        </section>

        <section class="card">
          <h3 class="card-section-title">Daily tasks</h3>
          <ul class="task-list">
            ${dailyTasks.map(t => `
              <li class="task-row">
                <span class="task-name">${t.name}</span>
                <span class="task-status ${t.done ? 'done' : 'todo'}">${t.done ? 'Done' : 'To do'}</span>
              </li>
            `).join('')}
          </ul>
        </section>
      </div>

      <section class="card senior-activity-card">
        <h3 class="card-section-title">Recent activity</h3>
        ${activityHtml}
      </section>
    </div>
  `;
}

/* ─────────────────────────────────────────────────────────
   FAMILY VIEW
───────────────────────────────────────────────────────── */
function renderFamilyView(container, summary) {
  const { current_user, today_doses, latest_vitals, adherence, recent_activities, linked_seniors, active_emergency_sos } = summary;
  const senior = linked_seniors?.[0] || {};
  const seniorName = senior.full_name || 'Your family member';
  const alertHtml = active_emergency_sos ? buildAlertBox(active_emergency_sos) : '';

  const dailyTasks = getDefaultDailyTasks(today_doses);
  const activityHtml = buildActivityList(recent_activities);

  container.innerHTML = `
    ${alertHtml}

    <!-- Patient info card -->
    <div class="card">
      <h2 class="patient-name-heading">${seniorName}</h2>
      <p class="patient-meta-line">
        ${senior.age ? senior.age + ' years' : ''}
        ${senior.location ? ' · ' + senior.location : ''}
      </p>
      <span class="badge-status badge-stable">Stable</span>
    </div>

    <!-- Vital signs -->
    <div class="card">
      <div class="card-section-title" style="margin-bottom:12px;">Vital signs</div>
      <div class="vitals-list">
        <div class="vitals-row">
          <span class="vitals-label">Blood pressure:</span>
          <span class="vitals-value">${latest_vitals ? parseInt(latest_vitals.systolic) + '/' + parseInt(latest_vitals.diastolic) + ' mmHg' : '—'}</span>
        </div>
        <div class="vitals-row">
          <span class="vitals-label">Heart rate:</span>
          <span class="vitals-value">${latest_vitals?.heart_rate ? latest_vitals.heart_rate + ' bpm' : '—'}</span>
        </div>
        <div class="vitals-row">
          <span class="vitals-label">Oxygen (SpO<sub>2</sub>):</span>
          <span class="vitals-value">${latest_vitals?.spo2 ? latest_vitals.spo2 + '%' : '—'}</span>
        </div>
        <div class="vitals-row" style="border-bottom:none;">
          <span class="vitals-label">Medicine adherence:</span>
          <span class="vitals-value">${adherence?.adherence_rate_7d || 86}%</span>
        </div>
      </div>
    </div>

    <!-- Medicines + Daily tasks -->
    <div class="grid-2" style="gap:16px;">
      <div class="card">
        <div class="card-section-title" style="margin-bottom:14px;">Medicines today</div>
        ${buildMedRowsSimple(today_doses)}
      </div>
      <div class="card">
        <div class="card-section-title" style="margin-bottom:14px;">Daily tasks</div>
        <ul class="task-list">
          ${getDefaultDailyTasks(today_doses).map(t => `
            <li class="task-row">
              <span class="task-name">${t.name}</span>
              <span class="task-status ${t.done ? 'done' : 'todo'}">${t.done ? 'Done' : 'To do'}</span>
            </li>
          `).join('')}
        </ul>
      </div>
    </div>

    <!-- Message the care team -->
    <div class="card">
      <div class="card-section-title" style="margin-bottom:12px;">Message the care team</div>
      <label class="form-label-clean">Your message</label>
      <textarea id="family-msg-input" class="form-textarea-clean" rows="3" placeholder="Type your message here…"></textarea>
      <div style="display:flex; gap:10px; margin-top:12px; flex-wrap:wrap;">
        <button class="btn btn-primary" onclick="window.CareNexa.sendFamilyMessage()">Send message</button>
        <button class="btn btn-outline" onclick="window.CareNexa.speakMessage()">Speak a message</button>
      </div>
    </div>

    <!-- Recent activity -->
    <div class="card">
      <div class="card-section-title" style="margin-bottom:10px;">Recent activity</div>
      ${activityHtml}
    </div>
  `;
}

/* ─────────────────────────────────────────────────────────
   CAREGIVER / DOCTOR VIEW
   Two sub-views: patient list → patient detail
───────────────────────────────────────────────────────── */
function renderCaregiverView(container, summary, role) {
  // Show patient list if no patient is selected
  if (!state._selectedPatient) {
    renderPatientList(container, summary, role);
  } else {
    renderPatientDetail(container, summary, role);
  }
}

function renderPatientList(container, summary, role) {
  const { linked_seniors, current_user } = summary;

  // Build dummy second patient for the demo (matches reference design)
  const patients = linked_seniors.length > 0 ? linked_seniors : [];
  const extraPatients = [
    { senior_id: 'DEMO_HAROLD', full_name: 'Harold Brooks', age: 81, location: 'Maple House, Room 4', status: 'needs_review' },
    { senior_id: 'DEMO_RUTH', full_name: 'Ruth Okafor', age: 74, location: 'Cedar House, Room 7', status: 'stable' }
  ];

  // Merge real + demo patients
  const allPatients = patients.map(p => ({ ...p, status: 'stable' })).concat(
    role === 'DOCTOR' ? extraPatients : [extraPatients[0]]
  );

  container.innerHTML = `
    <div class="card">
      <h2 class="card-section-title" style="font-size:22px; font-weight:700; margin-bottom:18px;">Patients</h2>
      <div style="font-size:14px; font-weight:600; margin-bottom:8px; color:var(--text-body);">Search by name or room</div>
      <input
        type="text"
        class="search-input"
        id="patient-search"
        placeholder=""
        oninput="window.CareNexa.filterPatients(this.value)"
      >
      <div id="patient-list">
        ${allPatients.map(p => `
          <div
            class="patient-card ${p.status === 'needs_review' ? 'needs-review' : ''}"
            data-patient-id="${p.senior_id}"
            data-patient-name="${p.full_name}"
            onclick="window.CareNexa.selectPatient('${p.senior_id}', '${p.full_name}', '${p.age || ''}', '${p.location || ''}', '${p.status || 'stable'}')"
          >
            <div class="patient-name">${p.full_name}</div>
            <div class="patient-meta">${p.location || ''}${p.age ? ' · ' + p.age + ' years' : ''}</div>
            <span class="badge-status ${p.status === 'needs_review' ? 'badge-needs-review' : 'badge-stable'}">
              ${p.status === 'needs_review' ? 'Needs review' : 'Stable'}
            </span>
          </div>
        `).join('')}
      </div>
    </div>
  `;
}

function renderPatientDetail(container, summary, role) {
  const { today_doses, latest_vitals, adherence, recent_activities } = summary;
  const patient = state._selectedPatient;
  const activityHtml = buildActivityList(recent_activities);

  const dailyTasks = getDefaultDailyTasks(today_doses);
  const needsReview = patient.status === 'needs_review';

  container.innerHTML = `
    <!-- Back button -->
    <button class="btn-back" onclick="window.CareNexa.backToPatientList()">
      ← All patients
    </button>

    <!-- Patient card -->
    <div class="card">
      <h2 class="patient-name-heading">${patient.name}</h2>
      <p class="patient-meta-line">${patient.age ? patient.age + ' years' : ''} ${patient.location ? ' · ' + patient.location : ''}</p>
      <span class="badge-status ${needsReview ? 'badge-needs-review' : 'badge-stable'}">
        ${needsReview ? 'Needs review' : 'Stable'}
      </span>
    </div>

    <!-- Vital signs -->
    <div class="card">
      <div class="card-section-title" style="margin-bottom:12px;">Vital signs</div>
      <div class="vitals-list">
        <div class="vitals-row">
          <span class="vitals-label">Blood pressure:</span>
          <span class="vitals-value" style="color:${needsReview ? '#b91c1c' : 'var(--text-heading)'};">
            ${needsReview ? '146/90 mmHg' : (latest_vitals ? parseInt(latest_vitals.systolic) + '/' + parseInt(latest_vitals.diastolic) + ' mmHg' : '128/82 mmHg')}
          </span>
        </div>
        <div class="vitals-row">
          <span class="vitals-label">Heart rate:</span>
          <span class="vitals-value">${needsReview ? '84 bpm' : (latest_vitals?.heart_rate ? latest_vitals.heart_rate + ' bpm' : '72 bpm')}</span>
        </div>
        <div class="vitals-row">
          <span class="vitals-label">Oxygen (SpO<sub>2</sub>):</span>
          <span class="vitals-value">${needsReview ? '94%' : (latest_vitals?.spo2 ? latest_vitals.spo2 + '%' : '97%')}</span>
        </div>
        <div class="vitals-row" style="border-bottom:none;">
          <span class="vitals-label">Medicine adherence:</span>
          <span class="vitals-value">${needsReview ? '61%' : (adherence?.adherence_rate_7d || 86) + '%'}</span>
        </div>
      </div>
    </div>

    <!-- Medicines + Tasks (2-col with filled rows for caregiver) -->
    <div class="grid-2" style="gap:16px;">
      <div class="card">
        <div class="card-section-title" style="margin-bottom:14px;">Medicines today</div>
        ${buildMedRowsFilled(today_doses)}
      </div>
      <div class="card">
        <div class="card-section-title" style="margin-bottom:14px;">Daily tasks</div>
        ${buildTaskRowsFilled(dailyTasks)}
        <div style="display:flex; gap:8px; margin-top:12px;">
          <input type="text" class="form-input-clean" id="new-task-input" placeholder="New task" style="flex:1; padding:8px 12px;">
          <button class="btn btn-primary" style="white-space:nowrap;" onclick="window.CareNexa.addTask()">Add task</button>
        </div>
      </div>
    </div>

    <!-- Clinical notes -->
    <div class="card">
      <div class="card-section-title" style="margin-bottom:10px;">Clinical notes</div>
      <p style="font-size:14px; color:var(--text-muted); padding-bottom:12px; border-bottom:1px solid var(--divider);">No notes yet.</p>
      <div style="margin-top:12px;">
        <label class="form-label-clean">Add a note</label>
        <textarea id="clinical-note-input" class="form-textarea-clean" rows="3" placeholder="Clinical observations…"></textarea>
        <button class="btn btn-primary" style="margin-top:10px;" onclick="window.CareNexa.saveClinicalNote()">Save note</button>
      </div>
    </div>

    <!-- Recent activity -->
    <div class="card">
      <div class="card-section-title" style="margin-bottom:10px;">Recent activity</div>
      ${activityHtml}
    </div>
  `;
}

function renderAdminView(container, summary) {
  const { current_user, recent_activities } = summary;
  const activityHtml = buildActivityList(recent_activities);
  container.innerHTML = `
    <div class="card">
      <h2 class="patient-name-heading">Admin Panel</h2>
      <p class="patient-meta-line">Logged in as ${current_user.full_name} · Administrator</p>
    </div>
    <div class="card">
      <div class="card-section-title" style="margin-bottom:10px;">Recent activity</div>
      ${activityHtml}
    </div>
  `;
}

/* ─────────────────────────────────────────────────────────
   BUILDER HELPERS
───────────────────────────────────────────────────────── */

/** Med rows — senior view (teal filled for Taken, outlined for Not yet) */
function buildMedRows(doses, isSenior = false) {
  if (!doses || doses.length === 0) {
    return '<p style="font-size:14px; color:var(--text-muted);">No medicines scheduled for today.</p>';
  }
  return doses.map(d => {
    const taken = d.status === 'TAKEN';
    return `
      <div class="med-row ${taken ? 'taken' : 'pending'}">
        <span class="med-name">${d.med_name || d.name} ${d.dosage} · ${formatTime(d.scheduled_time)}</span>
        <span class="med-status">${taken ? 'Taken' : 'Not yet'}</span>
      </div>
    `;
  }).join('');
}

/** Med rows — family view (plain list, no border boxes) */
function buildMedRowsSimple(doses) {
  if (!doses || doses.length === 0) {
    return '<p style="font-size:14px; color:var(--text-muted);">No medicines scheduled.</p>';
  }
  return `<ul class="task-list">` + doses.map(d => {
    const taken = d.status === 'TAKEN';
    return `
      <li class="task-row">
        <span class="task-name">${d.med_name || d.name} ${d.dosage} · ${formatTime(d.scheduled_time)}</span>
        <span class="task-status ${taken ? 'done' : 'todo'}">${taken ? 'Taken' : 'Not yet'}</span>
      </li>
    `;
  }).join('') + `</ul>`;
}

/** Med rows — caregiver view (teal filled rows, all boxed) */
function buildMedRowsFilled(doses) {
  if (!doses || doses.length === 0) {
    return '<p style="font-size:14px; color:var(--text-muted);">No medicines scheduled.</p>';
  }
  return doses.map(d => {
    const taken = d.status === 'TAKEN';
    return `
      <div class="med-row ${taken ? 'taken' : 'pending'}">
        <span class="med-name">${d.med_name || d.name} ${d.dosage} · ${formatTime(d.scheduled_time)}</span>
        <span class="med-status">${taken ? 'Taken' : 'Not yet'}</span>
      </div>
    `;
  }).join('');
}

/** Task rows — caregiver view (teal filled for Done) */
function buildTaskRowsFilled(tasks) {
  return tasks.map(t => `
    <div class="med-row ${t.done ? 'taken' : 'pending'}" style="margin-bottom:8px;">
      <span class="med-name">${t.name}</span>
      <span class="med-status">${t.done ? 'Done' : 'To do'}</span>
    </div>
  `).join('');
}

function buildAlertBox(sos) {
  return `
    <div class="alert-box">
      <div style="flex:1;">
        <div class="alert-box-title">Active alerts</div>
        <div class="alert-box-body"><strong>SOS: ${sos.senior_name || 'Patient'} needs help now.</strong></div>
        <div class="alert-box-time">Raised by ${sos.senior_name || 'Patient'} · ${sos.triggered_at ? sos.triggered_at.slice(11, 16) : 'just now'}</div>
      </div>
      <button class="btn btn-primary" onclick="window.CareNexa.acknowledgeAlert('${sos.id}')">
        I have seen this
      </button>
    </div>
  `;
}

function buildActivityList(activities) {
  if (!activities || activities.length === 0) {
    return '<div class="activity-empty">Nothing yet.</div>';
  }
  return activities.slice(0, 5).map(act => `
    <div style="font-size:14px; color:var(--text-body); padding:8px 0; border-bottom:1px solid var(--divider);">
      <span style="color:var(--text-muted); font-size:13px; margin-right:8px;">${act.created_at ? act.created_at.slice(11, 16) : ''}</span>
      ${act.message || act.title}
      ${act.senior_name ? `<span style="color:var(--text-muted); font-size:13px;"> (${act.senior_name})</span>` : ''}
    </div>
  `).join('');
}

function getDefaultDailyTasks(doses) {
  const tasks = [
    { name: 'Morning check-in', done: true },
    { name: 'Help with breakfast', done: true },
    { name: 'Blood pressure reading', done: false },
    { name: 'Afternoon walk (15 minutes)', done: false },
    { name: 'Evening medicine reminder', done: false }
  ];
  return tasks;
}

function getGreeting(firstName) {
  const h = new Date().getHours();
  const time = h < 12 ? 'morning' : h < 17 ? 'afternoon' : 'evening';
  return `Good ${time}, ${firstName}.`;
}

function formatTime(t) {
  if (!t) return '';
  // Convert "08:00" → "8:00 AM"
  try {
    const [h, m] = t.split(':').map(Number);
    const ampm = h >= 12 ? 'PM' : 'AM';
    const h12 = h % 12 || 12;
    return `${h12}:${String(m).padStart(2, '0')} ${ampm}`;
  } catch { return t; }
}
