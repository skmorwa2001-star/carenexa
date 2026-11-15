// CareNexa SilverBox - Medication Management View
import { api } from '../api.js';
import { state } from '../state.js';
import { speech } from '../speech.js';

export async function renderSilverBox(container) {
  container.innerHTML = '<div style="text-align:center;padding:48px;color:#64748b;">Loading SilverBox Medication Management...</div>';

  try {
    const [meds, adherence, todayDoses] = await Promise.all([
      api.getMedications(state.selectedSeniorId),
      api.getAdherence(state.selectedSeniorId),
      api.getTodayDoses(state.selectedSeniorId)
    ]);

    container.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; margin-bottom:24px;">
        <div>
          <h2>💊 SilverBox – Medication Management</h2>
          <p style="color:#64748b; font-size:15px; margin-top:4px;">Manage prescriptions, schedules, stock counts, and adherence analytics.</p>
        </div>
        <button class="btn btn-primary" onclick="window.CareNexa.openAddMedModal()">
          <span>➕</span> Add New Medicine
        </button>
      </div>

      <!-- Top Adherence & Refill Alert Summary -->
      <div class="grid-3" style="margin-bottom:24px;">
        <div class="card" style="border-left:6px solid #059669;">
          <span style="font-size:13px; font-weight:600; color:#64748b; text-transform:uppercase;">Weekly Adherence</span>
          <div style="font-size:28px; font-weight:800; color:#059669; margin-top:6px;">${adherence.adherence_rate_7d}%</div>
          <p style="font-size:13px; color:#64748b; margin-top:4px;">Streak: <strong>${adherence.current_streak_days} days</strong> | Grade: <span class="badge badge-success">${adherence.compliance_grade}</span></p>
        </div>

        <div class="card" style="border-left:6px solid #2563eb;">
          <span style="font-size:13px; font-weight:600; color:#64748b; text-transform:uppercase;">Active Prescriptions</span>
          <div style="font-size:28px; font-weight:800; color:#2563eb; margin-top:6px;">${meds.length} Medicines</div>
          <p style="font-size:13px; color:#64748b; margin-top:4px;">All doctor-verified regimens active</p>
        </div>

        <div class="card" style="border-left:6px solid #d97706;">
          <span style="font-size:13px; font-weight:600; color:#64748b; text-transform:uppercase;">Refill Countdown</span>
          <div style="font-size:28px; font-weight:800; color:#d97706; margin-top:6px;">
            ${meds.filter(m => m.total_stock <= m.low_stock_threshold).length} Low Stock
          </div>
          <p style="font-size:13px; color:#64748b; margin-top:4px;">Automated refill warnings enabled</p>
        </div>
      </div>

      <!-- Medication Inventory List -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Active Medications & Dosing Regimens</h3>
          <span class="badge badge-info">${meds.length} Active Items</span>
        </div>

        <div style="display:flex; flex-direction:column; gap:16px;">
          ${meds.length === 0 ? '<p style="color:#64748b; padding:20px;">No medications found. Click "Add New Medicine" to begin.</p>' :
            meds.map(m => `
              <div style="border:1px solid #e2e8f0; border-radius:12px; padding:20px; background:#ffffff; transition:var(--transition); box-shadow:var(--shadow-sm);">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:16px;">
                  <div style="flex:1; min-width:260px;">
                    <div style="display:flex; align-items:center; gap:10px;">
                      <span style="display:inline-block; width:12px; height:12px; border-radius:50%; background:${m.color_code || '#2563eb'};"></span>
                      <h4 style="font-size:20px; font-weight:700; color:#0f172a;">${m.name} <span style="color:#2563eb; font-weight:600;">${m.dosage}</span></h4>
                      <span class="badge badge-info">${m.form}</span>
                    </div>
                    <p style="font-size:14px; color:#334155; margin:6px 0 2px 0;"><strong>Instructions:</strong> ${m.instructions || 'Take as prescribed'}</p>
                    ${m.instructions_hi ? `<p style="font-size:13px; color:#64748b; font-style:italic;"><strong>हिन्दी:</strong> ${m.instructions_hi}</p>` : ''}
                    <div style="font-size:13px; color:#64748b; margin-top:8px;">
                      Prescribed by: <strong>${m.prescribed_by || 'Dr. Aris Thorne'}</strong> | Started: <strong>${m.start_date}</strong>
                    </div>
                  </div>

                  <!-- Schedule Slots & Stock -->
                  <div style="display:flex; flex-direction:column; align-items:flex-end; gap:8px;">
                    <div style="display:flex; gap:6px; flex-wrap:wrap;">
                      ${(m.schedules || []).map(s => `
                        <span class="badge badge-info" style="font-size:12px;">⏰ ${s.time_slot} (${s.scheduled_time})</span>
                      `).join('')}
                    </div>

                    <div style="display:flex; align-items:center; gap:10px; margin-top:4px;">
                      <span style="font-size:14px; font-weight:700; color:${m.total_stock <= m.low_stock_threshold ? '#dc2626' : '#059669'};">
                        ${m.total_stock} pills remaining
                      </span>
                      <button class="btn btn-outline" style="padding:4px 10px; font-size:12px;" onclick="window.CareNexa.refillPrompt('${m.id}', '${m.name}')">
                        ➕ Refill (+30)
                      </button>
                    </div>

                    <div style="display:flex; gap:8px; margin-top:6px;">
                      <button class="btn-speech" style="padding:4px 10px; font-size:12px;" onclick="window.CareNexa.speakText('${m.name} ${m.dosage}. ${m.instructions || ''}')">
                        🔊 Read Aloud
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            `).join('')
          }
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="card" style="color:#dc2626;">Failed to load SilverBox: ${err.message}</div>`;
  }
}
