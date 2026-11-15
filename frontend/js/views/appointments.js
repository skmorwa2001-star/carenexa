// CareNexa Appointments & Telehealth View
import { api } from '../api.js';
import { state } from '../state.js';

export async function renderAppointments(container) {
  container.innerHTML = '<div style="text-align:center;padding:48px;color:#64748b;">Loading Appointments & Telehealth...</div>';

  try {
    const appts = await api.getAppointments(state.selectedSeniorId);

    container.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; margin-bottom:24px;">
        <div>
          <h2>🩺 Appointments & Telehealth</h2>
          <p style="color:#64748b; font-size:15px; margin-top:4px;">Doctor consultations, clinic visits, and secure virtual video rooms.</p>
        </div>
        <button class="btn btn-primary" onclick="window.CareNexa.openScheduleApptModal()">
          <span>➕</span> Book New Consultation
        </button>
      </div>

      <!-- Telehealth Feature Spotlight -->
      <div class="card" style="margin-bottom:24px; background:linear-gradient(135deg, #eff6ff 0%, #ffffff 100%); border:1px solid #bfdbfe;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px;">
          <div>
            <span class="badge badge-info" style="font-size:12px;">Virtual Care Room</span>
            <h3 style="font-size:22px; color:#1e40af; margin-top:6px;">Integrated Telehealth Consultations</h3>
            <p style="font-size:14px; color:#334155; margin-top:4px; max-width:680px;">
              Seniors can consult Dr. Aris Thorne directly from home with one tap. High-definition video, audio readouts, and live prescription updates are synchronized into Care360.
            </p>
          </div>
          <a href="https://carenexa.health/telehealth/room-thorne-vance" target="_blank" class="btn btn-secondary" style="font-size:15px; padding:12px 20px;">
            📹 Open Telehealth Room
          </a>
        </div>
      </div>

      <!-- Scheduled Consultations List -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Consultation Schedule & Medical Notes</h3>
          <span class="badge badge-info">${appts.length} Appointments</span>
        </div>

        <div style="display:flex; flex-direction:column; gap:16px;">
          ${appts.length === 0 ? '<p style="color:#64748b; padding:20px;">No appointments scheduled. Click "Book New Consultation" to reserve a doctor slot.</p>' :
            appts.map(a => `
              <div style="border:1px solid #e2e8f0; border-radius:12px; padding:20px; background:#ffffff; box-shadow:var(--shadow-sm);">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:16px;">
                  <div>
                    <div style="display:flex; align-items:center; gap:10px;">
                      <h4 style="font-size:18px; font-weight:700; color:#0f172a;">${a.doctor_name}</h4>
                      <span class="badge badge-info">${a.specialty}</span>
                      <span class="badge ${a.status === 'CONFIRMED' ? 'badge-success' : 'badge-warning'}">${a.status}</span>
                    </div>
                    <div style="font-size:15px; font-weight:600; color:#2563eb; margin-top:4px;">
                      📅 Scheduled: ${a.appointment_time}
                    </div>
                    <div style="font-size:14px; color:#64748b; margin-top:2px;">
                      📍 Location: <strong>${a.clinic_address || 'Virtual Telehealth Consultation'}</strong>
                    </div>
                    ${a.symptoms_notes ? `
                      <div style="font-size:13px; color:#334155; margin-top:6px; background:#f8fafc; padding:8px 12px; border-radius:6px;">
                        <strong>Patient Notes:</strong> ${a.symptoms_notes}
                      </div>
                    ` : ''}
                  </div>

                  <div style="display:flex; flex-direction:column; align-items:flex-end; gap:8px;">
                    ${a.telehealth_url ? `
                      <a href="${a.telehealth_url}" target="_blank" class="btn btn-secondary" style="font-size:14px; padding:8px 14px;">
                        📹 Join Video Meeting
                      </a>
                    ` : ''}
                    <span style="font-size:12px; color:#059669; font-weight:600;">✓ Email confirmation dispatched</span>
                  </div>
                </div>
              </div>
            `).join('')
          }
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="card" style="color:#dc2626;">Failed to load Appointments: ${err.message}</div>`;
  }
}
