// CareNexa Master Frontend Application Controller
import { api } from './api.js';
import { state } from './state.js';
import { socket } from './socket.js';
import { speech } from './speech.js';

import { renderDashboard } from './views/dashboard.js';
import { renderSilverBox } from './views/silverbox.js';
import { renderCare360 } from './views/care360.js';
import { renderFamilyLink } from './views/familylink.js';
import { renderAppointments } from './views/appointments.js';
import { renderAIAssistant } from './views/ai-assistant.js';
import { renderNotifications } from './views/notifications.js';
import { renderAdmin } from './views/admin.js';

// Canvas Confetti Celebration Engine (Self-contained, zero external script dependencies!)
function triggerConfetti() {
  const canvas = document.createElement('canvas');
  canvas.style.position = 'fixed';
  canvas.style.top = '0';
  canvas.style.left = '0';
  canvas.style.width = '100vw';
  canvas.style.height = '100vh';
  canvas.style.pointerEvents = 'none';
  canvas.style.zIndex = '9999';
  document.body.appendChild(canvas);

  const ctx = canvas.getContext('2d');
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;

  const particles = [];
  const colors = ['#2563eb', '#059669', '#d97706', '#dc2626', '#8b5cf6', '#10b981'];

  for (let i = 0; i < 90; i++) {
    particles.push({
      x: canvas.width / 2,
      y: canvas.height / 2,
      vx: (Math.random() - 0.5) * 16,
      vy: (Math.random() - 0.7) * 16,
      size: Math.random() * 8 + 4,
      color: colors[Math.floor(Math.random() * colors.length)],
      alpha: 1,
      decay: Math.random() * 0.02 + 0.015
    });
  }

  function animate() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    let active = false;

    particles.forEach(p => {
      p.x += p.vx;
      p.y += p.vy;
      p.vy += 0.35; // gravity
      p.alpha -= p.decay;

      if (p.alpha > 0) {
        active = true;
        ctx.globalAlpha = p.alpha;
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
        ctx.fill();
      }
    });

    if (active) {
      requestAnimationFrame(animate);
    } else {
      canvas.remove();
    }
  }
  requestAnimationFrame(animate);
}

function applyTextSize(size) {
  const allowed = [15, 17, 20, 23];
  const nextSize = allowed.includes(Number(size)) ? Number(size) : 17;
  document.documentElement.style.setProperty('--app-font-size', `${nextSize}px`);
  localStorage.setItem('carenexa_text_size', String(nextSize));
  document.querySelectorAll('[data-text-size]').forEach((button) => {
    const active = Number(button.dataset.textSize) === nextSize;
    button.classList.toggle('active', active);
    button.setAttribute('aria-pressed', active ? 'true' : 'false');
  });
}

document.querySelectorAll('[data-text-size]').forEach((button) => {
  button.addEventListener('click', () => applyTextSize(button.dataset.textSize));
});

const savedTextSize = Number(localStorage.getItem('carenexa_text_size'));
applyTextSize(savedTextSize);

// Global App Object
window.CareNexa = {
  nav: (tab) => {
    state.setActiveTab(tab);
    document.querySelectorAll('.nav-link').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.tab === tab);
    });
    renderCurrentTab();
  },

  speakText: (text, lang) => {
    speech.speak(text, lang || (state.currentUser ? state.currentUser.preferred_language : 'en'));
  },

  takeDose: async (doseLogId, medName) => {
    try {
      await api.takeOrSkipDose(doseLogId, 'TAKEN');
      triggerConfetti();
      speech.speak(`Well done! Your dose of ${medName} has been recorded.`);
      renderCurrentTab();
    } catch (err) {
      alert('Failed to log dose: ' + err.message);
    }
  },

  skipDosePrompt: async (doseLogId, medName) => {
    const reason = prompt(`Reason for skipping ${medName}:`, 'Mild nausea');
    if (reason !== null) {
      try {
        await api.takeOrSkipDose(doseLogId, 'SKIPPED', reason);
        renderCurrentTab();
      } catch (err) {
        alert('Failed to skip dose: ' + err.message);
      }
    }
  },

  refillPrompt: async (medId, medName) => {
    try {
      await api.refillStock(medId, 30);
      alert(`Refill confirmed: 30 tablets added to ${medName}.`);
      renderCurrentTab();
    } catch (err) {
      alert('Refill error: ' + err.message);
    }
  },

  recordCheckin: (feeling, emoji) => {
    triggerConfetti();
    speech.speak(`Thank you! Your wellness status of ${feeling} was sent to your family.`);
    alert(`${emoji} Daily Check-In Recorded: Feeling ${feeling}! Sarah has been notified.`);
  },

  toggleSeniorMode: () => {
    const on = !state.seniorMode;
    state.setSeniorMode(on);
    renderHeader();
    renderCurrentTab();
    // Scroll to top so size changes feel intentional, not disorienting
    window.scrollTo({ top: 0, behavior: 'smooth' });
    // Announce to the user (and screen readers via aria-live if present)
    const msg = on
      ? '👓 Senior Mode ON — larger text, bigger buttons, high contrast.'
      : '👓 Senior Mode OFF — standard view restored.';
    socket.showToast(msg, on ? 'toast-success' : 'toast');
  },

  switchDemoRole: async (userId) => {
    try {
      const res = await api.demoSwitch(userId);
      state.setCurrentUser(res.user);
      renderHeader();
      window.CareNexa.nav('dashboard');
    } catch (err) {
      alert('Role switch failed: ' + err.message);
    }
  },

  // Emergency SOS Modal & 3-Second Countdown
  openSosModal: () => {
    const modal = document.getElementById('sos-countdown-modal');
    const countEl = document.getElementById('sos-countdown-num');
    modal.classList.add('open');

    let secondsLeft = 3;
    countEl.innerText = secondsLeft;

    if (window.CareNexa._sosTimer) clearInterval(window.CareNexa._sosTimer);

    window.CareNexa._sosTimer = setInterval(async () => {
      secondsLeft--;
      if (secondsLeft > 0) {
        countEl.innerText = secondsLeft;
      } else {
        clearInterval(window.CareNexa._sosTimer);
        modal.classList.remove('open');
        await window.CareNexa.dispatchSosTrigger();
      }
    }, 1000);
  },

  cancelSosModal: () => {
    if (window.CareNexa._sosTimer) clearInterval(window.CareNexa._sosTimer);
    document.getElementById('sos-countdown-modal').classList.remove('open');
  },

  dispatchSosTrigger: async () => {
    try {
      const shareGeo = confirm('Explicit Privacy Consent: Share your GPS coordinates with family and first responders?');
      let lat = null, lon = null;
      if (shareGeo && navigator.geolocation) {
        lat = 37.7749; lon = -122.4194; // fallback standard test coords
      }

      const res = await api.triggerSOS({
        senior_id: state.selectedSeniorId || (state.currentUser ? state.currentUser.id : null),
        latitude: lat,
        longitude: lon,
        share_location: shareGeo
      });

      alert(`🚨 Emergency SOS broadcasted!\nAlert ID: ${res.alert_id}\nFamily members and caregivers have been notified.`);
      renderCurrentTab();
    } catch (err) {
      alert('Failed to dispatch SOS: ' + err.message);
    }
  },

  resolveEmergencyPrompt: async (alertId) => {
    const notes = prompt('Caregiver / Family resolution notes:', 'Senior verified in good condition. Vitals checked.');
    if (notes) {
      try {
        await api.resolveEmergency(alertId, notes);
        document.getElementById('active-emergency-banner').style.display = 'none';
        state.setActiveEmergency(null);
        alert('Emergency alert resolved successfully.');
        renderCurrentTab();
      } catch (err) {
        alert('Failed to resolve emergency: ' + err.message);
      }
    }
  },

  // Vitals Modal
  openLogVitalsModal: () => {
    document.getElementById('log-vitals-modal').classList.add('open');
  },
  closeLogVitalsModal: () => {
    document.getElementById('log-vitals-modal').classList.remove('open');
  },
  submitLogVitals: async (e) => {
    e.preventDefault();
    const form = e.target;
    try {
      const res = await api.logVitals({
        senior_id: state.selectedSeniorId,
        systolic: parseFloat(form.systolic.value) || null,
        diastolic: parseFloat(form.diastolic.value) || null,
        blood_sugar: parseFloat(form.blood_sugar.value) || null,
        sugar_context: form.sugar_context.value,
        heart_rate: parseInt(form.heart_rate.value) || null,
        spo2: parseFloat(form.spo2.value) || null,
        notes: form.notes.value
      });

      window.CareNexa.closeLogVitalsModal();
      if (res.is_abnormal) {
        alert(`⚠️ Vitals Alert: ${res.abnormal_reason}\nFamily notified.`);
      } else {
        alert('✓ Vitals logged and within normal target range.');
      }
      renderCurrentTab();
    } catch (err) {
      alert('Error logging vitals: ' + err.message);
    }
  },

  // Add Med Modal
  openAddMedModal: () => {
    document.getElementById('add-med-modal').classList.add('open');
  },
  closeAddMedModal: () => {
    document.getElementById('add-med-modal').classList.remove('open');
  },
  submitAddMed: async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      await api.request('/medications', {
        method: 'POST',
        body: JSON.stringify({
          name: f.med_name.value,
          dosage: f.dosage.value,
          form: f.form.value,
          instructions: f.instructions.value,
          instructions_hi: f.instructions_hi.value,
          time_slots: [f.time_slot.value],
          scheduled_times: [f.scheduled_time.value],
          total_stock: parseInt(f.total_stock.value) || 30,
          low_stock_threshold: parseInt(f.low_stock_threshold.value) || 5,
          start_date: new Date().toISOString().slice(0, 10),
          color_code: f.color_code.value
        })
      });
      window.CareNexa.closeAddMedModal();
      alert('Medicine added to SilverBox schedule.');
      renderCurrentTab();
    } catch (err) {
      alert('Add med error: ' + err.message);
    }
  },

  // Family Invite Modal
  openInviteFamilyModal: () => {
    document.getElementById('invite-family-modal').classList.add('open');
  },
  closeInviteFamilyModal: () => {
    document.getElementById('invite-family-modal').classList.remove('open');
  },
  submitInviteFamily: async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      const res = await api.sendFamilyInvite({
        relative_email: f.relative_email.value,
        relationship_type: f.relationship_type.value,
        can_view_vitals: f.can_view_vitals.checked,
        can_manage_meds: f.can_manage_meds.checked,
        can_receive_emergency_alerts: f.can_receive_emergency_alerts.checked,
        location_sharing_consent: f.location_sharing_consent.checked
      });
      window.CareNexa.closeInviteFamilyModal();
      alert(`Invitation generated!\nInvite Code: ${res.invite_code}\nEmail dispatch sent.`);
      renderCurrentTab();
    } catch (err) {
      alert('Invitation error: ' + err.message);
    }
  },

  // Accept Invite Modal
  openAcceptInviteModal: () => {
    const code = prompt('Enter 10-character CareLink Invitation Code (e.g. CARE-12AB34):');
    if (code) {
      api.acceptInvite(code).then(res => {
        alert(res.message);
        renderCurrentTab();
      }).catch(err => alert('Accept error: ' + err.message));
    }
  },

  // Schedule Appointment Modal
  openScheduleApptModal: () => {
    document.getElementById('schedule-appt-modal').classList.add('open');
  },
  closeScheduleApptModal: () => {
    document.getElementById('schedule-appt-modal').classList.remove('open');
  },
  submitScheduleAppt: async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      await api.scheduleAppointment({
        senior_id: state.selectedSeniorId,
        doctor_name: f.doctor_name.value,
        specialty: f.specialty.value,
        appointment_time: f.appointment_time.value,
        clinic_address: f.clinic_address.value,
        symptoms_notes: f.symptoms_notes.value
      });
      window.CareNexa.closeScheduleApptModal();
      alert('Appointment scheduled with email reminder.');
      renderCurrentTab();
    } catch (err) {
      alert('Scheduling error: ' + err.message);
    }
  },

  switchLanguage: (lang) => {
    if (state.currentUser) state.currentUser.preferred_language = lang;
    renderCurrentTab();
  },

  signOut: () => {
    state.currentUser = null;
    state._selectedPatient = null;
    document.getElementById('view-container').innerHTML =
      '<div style="text-align:center;padding:60px;color:#6b6b6b;">Signed out. Refresh to sign in again.</div>';
    document.getElementById('header-user-display').textContent = '';
  },

  readDayAloud: (name) => {
    const rows = document.querySelectorAll('.med-row');
    let text = `Here is your day, ${name}. `;
    rows.forEach(r => { text += r.textContent.trim().replace(/\s+/g,' ') + '. '; });
    speech.speak(text, state.currentUser?.preferred_language || 'en');
  },

  sendCareTeamMessage: () => {
    const inp = document.getElementById('senior-msg-input');
    if (!inp || !inp.value.trim()) return;
    const conf = document.getElementById('senior-msg-confirm');
    if (conf) conf.style.display = 'block';
    socket.showToast('Message sent to your care team.', 'toast-success');
    inp.value = '';
  },

  sendFamilyMessage: () => {
    const inp = document.getElementById('family-msg-input');
    if (!inp || !inp.value.trim()) return;
    socket.showToast('Message sent to care team.', 'toast-success');
    inp.value = '';
  },

  speakMessage: () => {
    const inp = document.getElementById('senior-msg-input') || document.getElementById('family-msg-input');
    if (!inp) return;
    const text = inp.value.trim() || 'Please type your message first.';
    speech.speak(text, state.currentUser?.preferred_language || 'en');
  },

  acknowledgeAlert: async (alertId) => {
    try {
      await api.resolveEmergency(alertId, 'Acknowledged by care team.');
      socket.showToast('Alert acknowledged.', 'toast-success');
      renderCurrentTab();
    } catch (err) {
      socket.showToast('Could not acknowledge: ' + err.message, 'toast-error');
    }
  },

  selectPatient: (id, name, age, location, status) => {
    state._selectedPatient = { id, name, age, location, status };
    if (!id.startsWith('DEMO')) state.selectedSeniorId = id;
    renderCurrentTab();
  },

  backToPatientList: () => {
    state._selectedPatient = null;
    renderCurrentTab();
  },

  filterPatients: (query) => {
    document.querySelectorAll('.patient-card').forEach(card => {
      card.style.display = card.textContent.toLowerCase().includes(query.toLowerCase()) ? '' : 'none';
    });
  },

  addTask: () => {
    const inp = document.getElementById('new-task-input');
    if (!inp || !inp.value.trim()) return;
    socket.showToast('Task added.', 'toast-success');
    inp.value = '';
  },

  saveClinicalNote: () => {
    const inp = document.getElementById('clinical-note-input');
    if (!inp || !inp.value.trim()) return;
    socket.showToast('Clinical note saved.', 'toast-success');
    inp.value = '';
  },

  callEmergency: () => {
    socket.showToast('Connecting to emergency number 112...', 'toast-warning');
  }
};

function renderHeader() {
  const user = state.currentUser;
  const demoUsers = state.demoUsers;
  const userDisplay = document.getElementById('header-user-display');
  const roleSelect = document.getElementById('demo-role-select');

  if (userDisplay && user) {
    const roleLabel = {
      SENIOR: 'Senior',
      FAMILY: 'Family',
      CAREGIVER: 'Caregiver',
      DOCTOR: 'Doctor',
      ADMIN: 'Admin'
    }[user.role] || user.role;
    userDisplay.textContent = `${user.full_name} · ${roleLabel}`;
  }

  // Show/hide language selector
  const langSel = document.getElementById('header-lang-select');
  if (langSel && user) {
    langSel.style.display = (user.role === 'FAMILY' || user.role === 'SENIOR') ? 'block' : 'none';
    langSel.value = user.preferred_language || 'en';
  }

  if (roleSelect && demoUsers.length > 0) {
    roleSelect.innerHTML = demoUsers.map(u => `
      <option value="${u.id}" ${user && user.id === u.id ? 'selected' : ''}>
        ${u.role === 'SENIOR' ? '👵' : u.role === 'FAMILY' ? '👩‍👧' : u.role === 'CAREGIVER' ? '👨‍⚕️' : u.role === 'DOCTOR' ? '🩺' : '🛡️'}
        ${u.full_name} (${u.role})
      </option>
    `).join('');
  }

  // Update Senior Mode toggle button — keep it always visible & correct
  const toggleBtn = document.getElementById('btn-toggle-senior-mode');
  if (toggleBtn) {
    const on = state.seniorMode;
    toggleBtn.textContent = on ? '👓 Senior Mode: ON' : '👓 Senior Mode: OFF';
    // Reset any stale inline style so CSS cascade takes over
    toggleBtn.removeAttribute('style');
    toggleBtn.className = on ? 'btn btn-secondary' : 'btn btn-outline';
    // Accessible: announce current state
    toggleBtn.setAttribute('aria-pressed', on ? 'true' : 'false');
    toggleBtn.setAttribute('title', on
      ? 'Currently in Senior Mode (larger text, high contrast). Click to disable.'
      : 'Enable Senior Mode for larger text and high-contrast accessibility.');
  }
}

function renderCurrentTab() {
  const container = document.getElementById('view-container');
  if (!container) return;

  switch (state.activeTab) {
    case 'dashboard': renderDashboard(container); break;
    case 'silverbox': renderSilverBox(container); break;
    case 'care360': renderCare360(container); break;
    case 'familylink': renderFamilyLink(container); break;
    case 'appointments': renderAppointments(container); break;
    case 'ai-assistant': renderAIAssistant(container); break;
    case 'notifications': renderNotifications(container); break;
    case 'admin': renderAdmin(container); break;
    default: renderDashboard(container); break;
  }
}

// Application Startup Bootstrap
async function initApp() {
  console.log('[CareNexa] Initializing frontend application...');
  // Always show demo toolbar
  document.body.classList.add('demo-mode');
  socket.connect();

  try {
    const demoUsers = await api.getDemoUsers();
    state.demoUsers = demoUsers;

    // Default to Senior Eleanor Vance for testing
    const defaultSenior = demoUsers.find(u => u.role === 'SENIOR') || demoUsers[0];
    const loginRes = await api.demoSwitch(defaultSenior.id);
    state.setCurrentUser(loginRes.user);

    renderHeader();
    renderCurrentTab();

    // Check for active emergencies
    const activeEmergencies = await api.getActiveEmergency();
    if (activeEmergencies.length > 0) {
      const active = activeEmergencies[0];
      state.setActiveEmergency(active);
      const banner = document.getElementById('active-emergency-banner');
      if (banner) {
        banner.style.display = 'block';
        banner.innerHTML = `
          <div style="display:flex; justify-content:space-between; align-items:center; max-width:1400px; margin:0 auto;">
            <span>🚨 ACTIVE EMERGENCY: ${active.senior_name} pressed SOS at ${active.triggered_at}! Immediate attention required.</span>
            <button class="btn btn-outline" style="color:#ffffff; border-color:#ffffff; padding:4px 12px;" onclick="window.CareNexa.resolveEmergencyPrompt('${active.id}')">
              Mark Resolved
            </button>
          </div>
        `;
      }
    }
  } catch (err) {
    console.error('[CareNexa Init Error]', err);
  }

  // Attach tab navigation clicks
  document.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', () => {
      window.CareNexa.nav(link.dataset.tab);
    });
  });

  // Attach demo role switcher change event
  const roleSelect = document.getElementById('demo-role-select');
  if (roleSelect) {
    roleSelect.addEventListener('change', (e) => {
      window.CareNexa.switchDemoRole(e.target.value);
    });
  }

  // Real-time refresh listeners
  state.on('refresh_data', (event) => {
    console.log('[CareNexa Re-rendering active tab for real-time event]', event);
    renderCurrentTab();
  });

  state.on('emergency_changed', (alert) => {
    const banner = document.getElementById('active-emergency-banner');
    if (!banner) return;
    if (alert) {
      banner.style.display = 'block';
      banner.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; max-width:1400px; margin:0 auto;">
          <span>🚨 ACTIVE EMERGENCY: ${alert.senior_name} pressed SOS! Immediate attention required.</span>
          <button class="btn btn-outline" style="color:#ffffff; border-color:#ffffff; padding:4px 12px;" onclick="window.CareNexa.resolveEmergencyPrompt('${alert.alert_id || alert.id}')">
            Mark Resolved
          </button>
        </div>
      `;
    } else {
      banner.style.display = 'none';
    }
  });
}

document.addEventListener('DOMContentLoaded', initApp);
