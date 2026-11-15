// CareNexa Admin & Security Console View
import { api } from '../api.js';

export async function renderAdmin(container) {
  container.innerHTML = '<div style="text-align:center;padding:48px;color:#64748b;">Loading Admin Telemetry & Audit Logs...</div>';

  try {
    const [stats, auditLogs] = await Promise.all([
      api.getAdminStats(),
      api.getAuditLogs()
    ]);

    container.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; margin-bottom:24px;">
        <div>
          <h2>🛡️ Admin & Security Console</h2>
          <p style="color:#64748b; font-size:15px; margin-top:4px;">System health telemetry, user RBAC breakdown, and immutable security audit trail.</p>
        </div>
        <span class="badge badge-success" style="font-size:14px; padding:6px 14px;">
          ✓ ${stats.database_status}
        </span>
      </div>

      <!-- Telemetry Cards -->
      <div class="grid-4" style="margin-bottom:24px;">
        <div class="card">
          <span style="font-size:13px; font-weight:600; color:#64748b; text-transform:uppercase;">Overall Adherence</span>
          <div style="font-size:32px; font-weight:800; color:#059669; margin-top:6px;">${stats.overall_adherence_rate}%</div>
          <p style="font-size:13px; color:#64748b; margin-top:4px;">${stats.total_dose_logs_recorded} recorded dose events</p>
        </div>

        <div class="card">
          <span style="font-size:13px; font-weight:600; color:#64748b; text-transform:uppercase;">Active Prescriptions</span>
          <div style="font-size:32px; font-weight:800; color:#2563eb; margin-top:6px;">${stats.total_active_medications}</div>
          <p style="font-size:13px; color:#64748b; margin-top:4px;">Across all registered seniors</p>
        </div>

        <div class="card">
          <span style="font-size:13px; font-weight:600; color:#64748b; text-transform:uppercase;">Vitals Logged</span>
          <div style="font-size:32px; font-weight:800; color:#7c3aed; margin-top:6px;">${stats.total_vitals_logged}</div>
          <p style="font-size:13px; color:#64748b; margin-top:4px;">Clinical readings tracked</p>
        </div>

        <div class="card">
          <span style="font-size:13px; font-weight:600; color:#64748b; text-transform:uppercase;">Audit Trail Records</span>
          <div style="font-size:32px; font-weight:800; color:#d97706; margin-top:6px;">${stats.total_audit_events}</div>
          <p style="font-size:13px; color:#64748b; margin-top:4px;">Append-only security log size</p>
        </div>
      </div>

      <!-- Immutable Security Audit Trail Table -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">📜 Immutable Security Audit Trail</h3>
          <span class="badge badge-info">Append-Only Verification</span>
        </div>

        <div style="overflow-x:auto;">
          <table style="width:100%; border-collapse:collapse; font-size:13px; text-align:left;">
            <thead>
              <tr style="border-bottom:2px solid #e2e8f0; color:#64748b;">
                <th style="padding:10px 12px;">Timestamp</th>
                <th style="padding:10px 12px;">Actor</th>
                <th style="padding:10px 12px;">Action</th>
                <th style="padding:10px 12px;">Resource</th>
                <th style="padding:10px 12px;">Details</th>
              </tr>
            </thead>
            <tbody>
              ${auditLogs.map(log => `
                <tr style="border-bottom:1px solid #f1f5f9;">
                  <td style="padding:10px 12px; font-family:monospace; color:#64748b;">
                    ${log.timestamp ? log.timestamp.slice(0, 19).replace('T', ' ') : 'Just now'}
                  </td>
                  <td style="padding:10px 12px; font-weight:600;">
                    ${log.actor_name || 'System'} <span class="badge badge-info" style="font-size:10px;">${log.actor_role || 'SYSTEM'}</span>
                  </td>
                  <td style="padding:10px 12px;">
                    <span class="badge ${log.action.includes('SOS') ? 'badge-danger' : log.action.includes('DOSE') ? 'badge-success' : 'badge-info'}">
                      ${log.action}
                    </span>
                  </td>
                  <td style="padding:10px 12px; color:#64748b;">${log.resource_type}</td>
                  <td style="padding:10px 12px; max-width:320px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                    ${log.details || '—'}
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="card" style="color:#dc2626;">Admin access requires administrator privileges: ${err.message}</div>`;
  }
}
