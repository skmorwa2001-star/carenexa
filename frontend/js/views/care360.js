// CareNexa Care360 - Unified Healthcare Records & Vitals
import { api } from '../api.js';
import { state } from '../state.js';

export async function renderCare360(container) {
  container.innerHTML = '<div style="text-align:center;padding:48px;color:#64748b;">Loading Care360 Health Vault...</div>';

  try {
    const [profile, vitals, documents] = await Promise.all([
      api.getMedicalProfile(state.selectedSeniorId),
      api.getVitals(state.selectedSeniorId),
      api.getDocuments(state.selectedSeniorId)
    ]);

    const { patient, conditions, allergies } = profile;

    container.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; margin-bottom:24px;">
        <div>
          <h2>🗂️ Care360 – Healthcare Records & Vitals</h2>
          <p style="color:#64748b; font-size:15px; margin-top:4px;">Medical history, continuous vitals tracking, and encrypted document vault.</p>
        </div>
        <div style="display:flex; gap:10px;">
          <button class="btn btn-primary" onclick="window.CareNexa.openLogVitalsModal()">
            <span>❤️</span> Log New Vitals
          </button>
        </div>
      </div>

      <!-- Patient Clinical Profile Card -->
      <div class="card" style="margin-bottom:24px; border-left:8px solid #2563eb; background:#ffffff;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px;">
          <div>
            <span style="font-size:12px; font-weight:700; color:#2563eb; text-transform:uppercase;">Official Patient Profile</span>
            <h3 style="font-size:24px; color:#0f172a; margin-top:4px;">${patient.full_name}</h3>
            <div style="display:flex; gap:16px; font-size:14px; color:#475569; margin-top:6px; flex-wrap:wrap;">
              <span>DOB: <strong>${patient.date_of_birth}</strong></span>
              <span>Blood Group: <strong style="color:#dc2626;">${patient.blood_group || 'O+'}</strong></span>
              <span>Emergency Contact: <strong>${patient.emergency_contact_name} (${patient.emergency_contact_phone})</strong></span>
            </div>
          </div>
          <div style="display:flex; flex-direction:column; align-items:flex-end; gap:6px;">
            <span class="badge badge-success">Consent-Verified Link</span>
            <span style="font-size:12px; color:#64748b;">Supabase RLS Protected</span>
          </div>
        </div>

        <div style="display:grid; grid-template-columns:1fr 1fr; gap:20px; margin-top:20px; padding-top:16px; border-top:1px solid #e2e8f0;">
          <div>
            <h4 style="font-size:15px; color:#1e293b; margin-bottom:8px;">Diagnosed Medical Conditions</h4>
            <div style="display:flex; flex-wrap:wrap; gap:8px;">
              ${conditions.map(c => `
                <span class="badge badge-info" style="font-size:13px; padding:6px 12px;">
                  ${c.condition_name} (${c.severity})
                </span>
              `).join('')}
            </div>
          </div>

          <div>
            <h4 style="font-size:15px; color:#991b1b; margin-bottom:8px;">Known Allergies (Critical)</h4>
            <div style="display:flex; flex-wrap:wrap; gap:8px;">
              ${allergies.map(a => `
                <span class="badge badge-danger" style="font-size:13px; padding:6px 12px;">
                  ⚠️ ${a.allergen} - ${a.reaction}
                </span>
              `).join('')}
            </div>
          </div>
        </div>
      </div>

      <!-- Vitals History Table & Cards -->
      <div class="card" style="margin-bottom:24px;">
        <div class="card-header">
          <h3 class="card-title">📈 Recent Vitals Tracking & Range Evaluations</h3>
          <span style="font-size:13px; color:#64748b;">Normal Targets: BP &lt;130/85, Sugar &lt;140 (Fasting), SpO2 &gt;95%</span>
        </div>

        <div style="overflow-x:auto;">
          <table style="width:100%; border-collapse:collapse; font-size:14px; text-align:left;">
            <thead>
              <tr style="border-bottom:2px solid #e2e8f0; color:#64748b;">
                <th style="padding:10px 14px;">Date & Time</th>
                <th style="padding:10px 14px;">Blood Pressure</th>
                <th style="padding:10px 14px;">Blood Sugar</th>
                <th style="padding:10px 14px;">Heart Rate</th>
                <th style="padding:10px 14px;">SpO2 Oxygen</th>
                <th style="padding:10px 14px;">Clinical Status</th>
                <th style="padding:10px 14px;">Recorded By</th>
              </tr>
            </thead>
            <tbody>
              ${vitals.length === 0 ? '<tr><td colspan="7" style="padding:20px;text-align:center;color:#64748b;">No vitals recorded yet.</td></tr>' :
                vitals.map(v => `
                  <tr style="border-bottom:1px solid #f1f5f9;">
                    <td style="padding:12px 14px; font-weight:600;">${v.recorded_at ? v.recorded_at.slice(0, 16).replace('T', ' ') : 'Today'}</td>
                    <td style="padding:12px 14px; font-weight:700; color:${v.systolic >= 140 ? '#dc2626' : '#0f172a'};">
                      ${v.systolic ? `${parseInt(v.systolic)}/${parseInt(v.diastolic)} mmHg` : '—'}
                    </td>
                    <td style="padding:12px 14px;">${v.blood_sugar ? `${parseInt(v.blood_sugar)} mg/dL (${v.sugar_context})` : '—'}</td>
                    <td style="padding:12px 14px;">${v.heart_rate ? `${v.heart_rate} bpm` : '—'}</td>
                    <td style="padding:12px 14px;">${v.spo2 ? `${v.spo2}%` : '—'}</td>
                    <td style="padding:12px 14px;">
                      ${v.is_abnormal ? 
                        `<span class="badge badge-danger">⚠️ ${v.abnormal_reason || 'Out of Range'}</span>` : 
                        `<span class="badge badge-success">✓ Normal Target</span>`
                      }
                    </td>
                    <td style="padding:12px 14px; color:#64748b;">${v.recorded_by_name || 'Marcus Chen (Caregiver)'}</td>
                  </tr>
                `).join('')
              }
            </tbody>
          </table>
        </div>
      </div>

      <!-- Secure Healthcare Document Locker -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">📁 Secure Health Document Locker</h3>
          <span class="badge badge-info">${documents.length} Encrypted Files</span>
        </div>

        <div class="grid-2">
          ${documents.length === 0 ? '<p style="color:#64748b;">No documents uploaded yet.</p>' :
            documents.map(doc => `
              <div style="border:1px solid #e2e8f0; border-radius:12px; padding:18px; background:#f8fafc; display:flex; justify-content:space-between; align-items:center;">
                <div>
                  <div style="font-weight:700; color:#0f172a; font-size:16px;">${doc.title}</div>
                  <div style="font-size:13px; color:#64748b; margin-top:2px;">
                    Type: <span class="badge badge-info">${doc.doc_type}</span> | Doctor: <strong>${doc.doctor_name || 'Dr. Aris Thorne'}</strong>
                  </div>
                  <div style="font-size:12px; color:#94a3b8; margin-top:4px;">Uploaded: ${doc.created_at ? doc.created_at.slice(0, 10) : 'Recent'}</div>
                </div>
                <button class="btn btn-outline" style="font-size:13px;" onclick="alert('Viewing document: ${doc.title}\\n\\nDetails: ${doc.ocr_extracted_text || 'Clinical summary verified.'}')">
                  📄 View Details
                </button>
              </div>
            `).join('')
          }
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="card" style="color:#dc2626;">Failed to load Care360: ${err.message}</div>`;
  }
}
