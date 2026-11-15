// CareNexa FamilyLink - Consent & Care Circle Coordination
import { api } from '../api.js';
import { state } from '../state.js';

export async function renderFamilyLink(container) {
  container.innerHTML = '<div style="text-align:center;padding:48px;color:#64748b;">Loading FamilyLink Circle...</div>';

  try {
    const links = await api.getFamilyLinks();

    container.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; margin-bottom:24px;">
        <div>
          <h2>👨‍👩‍👧 FamilyLink – Care Circle & Consent Permissions</h2>
          <p style="color:#64748b; font-size:15px; margin-top:4px;">Connect family members and caregivers with two-way consent verification.</p>
        </div>
        <div style="display:flex; gap:10px;">
          <button class="btn btn-outline" onclick="window.CareNexa.openAcceptInviteModal()">
            🔑 Accept Invite Code
          </button>
          <button class="btn btn-primary" onclick="window.CareNexa.openInviteFamilyModal()">
            ➕ Invite Family / Caregiver
          </button>
        </div>
      </div>

      <!-- Consent & Security Notice -->
      <div class="card" style="margin-bottom:24px; background:#eff6ff; border:1px solid #bfdbfe;">
        <div style="display:flex; gap:14px; align-items:flex-start;">
          <span style="font-size:24px;">🔒</span>
          <div>
            <h4 style="font-size:16px; color:#1e40af; margin-bottom:4px;">Consent-First Healthcare Security</h4>
            <p style="font-size:14px; color:#1e3a8a; line-height:1.5;">
              Under CareNexa's privacy protocols, family members and caregivers <strong>cannot</strong> access health metrics or medication records without explicit authorization from the elderly user. Each member's access level is configurable below.
            </p>
          </div>
        </div>
      </div>

      <!-- Connected Care Circle Table -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Authorized Care Circle Connections</h3>
          <span class="badge badge-info">${links.length} Connected Members</span>
        </div>

        <div style="display:flex; flex-direction:column; gap:16px;">
          ${links.length === 0 ? '<p style="color:#64748b; padding:20px;">No connected members yet. Use the buttons above to invite family.</p>' :
            links.map(link => `
              <div style="border:1px solid #e2e8f0; border-radius:12px; padding:20px; background:#ffffff; box-shadow:var(--shadow-sm);">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:16px;">
                  <div>
                    <div style="display:flex; align-items:center; gap:10px;">
                      <h4 style="font-size:18px; font-weight:700; color:#0f172a;">
                        ${state.currentUser.role === 'SENIOR' ? link.relative_name : link.senior_name}
                      </h4>
                      <span class="badge ${link.status === 'ACCEPTED' ? 'badge-success' : 'badge-warning'}">
                        ${link.status}
                      </span>
                      <span class="badge badge-info">${link.relationship_type}</span>
                    </div>
                    <div style="font-size:14px; color:#64748b; margin-top:4px;">
                      Email: <strong>${state.currentUser.role === 'SENIOR' ? link.relative_email : link.senior_email}</strong> | 
                      Phone: <strong>${state.currentUser.role === 'SENIOR' ? (link.relative_phone || '—') : (link.senior_phone || '—')}</strong>
                    </div>
                    ${link.invite_code && link.status === 'PENDING' ? `
                      <div style="font-size:13px; color:#d97706; margin-top:4px;">
                        Pending Code: <code style="background:#fef3c7; padding:2px 6px; border-radius:4px; font-weight:700;">${link.invite_code}</code>
                      </div>
                    ` : ''}
                  </div>

                  <!-- Permission Badges / Consent Toggles -->
                  <div style="display:flex; flex-direction:column; align-items:flex-end; gap:8px;">
                    <div style="display:flex; gap:6px; flex-wrap:wrap;">
                      <span class="badge ${link.can_view_vitals ? 'badge-success' : 'badge-warning'}">
                        ${link.can_view_vitals ? '✓ Vitals Access' : '✕ No Vitals'}
                      </span>
                      <span class="badge ${link.can_manage_meds ? 'badge-success' : 'badge-warning'}">
                        ${link.can_manage_meds ? '✓ Meds Logging' : '✕ No Meds'}
                      </span>
                      <span class="badge ${link.can_receive_emergency_alerts ? 'badge-danger' : 'badge-warning'}">
                        ${link.can_receive_emergency_alerts ? '🚨 SOS Alert Recipient' : '✕ No SOS'}
                      </span>
                    </div>

                    ${state.currentUser.role === 'SENIOR' || state.currentUser.role === 'ADMIN' ? `
                      <button class="btn btn-outline" style="font-size:12px; padding:4px 10px; margin-top:6px;" onclick="window.CareNexa.togglePermission('${link.id}', ${!link.can_view_vitals})">
                        Toggle Vitals Permission
                      </button>
                    ` : ''}
                  </div>
                </div>
              </div>
            `).join('')
          }
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="card" style="color:#dc2626;">Failed to load FamilyLink: ${err.message}</div>`;
  }
}
