// CareNexa Notification Center View with Email Delivery Tracking
import { api } from '../api.js';

export async function renderNotifications(container) {
  container.innerHTML = '<div style="text-align:center;padding:48px;color:#64748b;">Loading Notifications & Delivery Tracking...</div>';

  try {
    const notifs = await api.getNotifications();

    container.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; margin-bottom:24px;">
        <div>
          <h2>🔔 Notification Center & Delivery Logs</h2>
          <p style="color:#64748b; font-size:15px; margin-top:4px;">Real-time dose reminders, abnormal vitals warnings, and tracked email delivery statuses.</p>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Notification Delivery History</h3>
          <span class="badge badge-info">${notifs.length} Tracked Dispatches</span>
        </div>

        <div style="display:flex; flex-direction:column; gap:14px;">
          ${notifs.length === 0 ? '<p style="color:#64748b; padding:20px;">No notifications recorded yet.</p>' :
            notifs.map(n => `
              <div style="border:1px solid #e2e8f0; border-radius:12px; padding:18px; background:${n.is_read ? '#ffffff' : '#f0fdf4'}; display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:12px; transition:var(--transition);">
                <div style="flex:1; min-width:260px;">
                  <div style="display:flex; align-items:center; gap:8px;">
                    <span style="font-size:18px;">
                      ${n.type === 'EMERGENCY_SOS' ? '🚨' : n.type === 'VITALS_WARNING' ? '⚠️' : n.type === 'DOSE_REMINDER' ? '💊' : '📢'}
                    </span>
                    <strong style="color:#0f172a; font-size:16px;">${n.title}</strong>
                    <span class="badge ${n.type === 'EMERGENCY_SOS' ? 'badge-danger' : n.type === 'VITALS_WARNING' ? 'badge-warning' : 'badge-info'}">
                      ${n.type}
                    </span>
                  </div>
                  <p style="font-size:14px; color:#334155; margin-top:4px;">${n.message}</p>
                  <div style="font-size:12px; color:#94a3b8; margin-top:6px;">
                    Dispatched at: ${n.created_at ? n.created_at.slice(0, 16).replace('T', ' ') : 'Just now'}
                  </div>
                </div>

                <div style="display:flex; flex-direction:column; align-items:flex-end; gap:6px;">
                  <div style="display:flex; align-items:center; gap:6px;">
                    <span style="font-size:12px; color:#64748b;">Email Status:</span>
                    <span class="badge ${n.email_status === 'DELIVERED' ? 'badge-success' : n.email_status === 'SENT' ? 'badge-info' : 'badge-warning'}">
                      ${n.email_status || 'IN_APP'}
                    </span>
                  </div>
                  ${n.email_recipient ? `<span style="font-size:12px; color:#64748b;">To: ${n.email_recipient}</span>` : ''}
                </div>
              </div>
            `).join('')
          }
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="card" style="color:#dc2626;">Failed to load Notifications: ${err.message}</div>`;
  }
}
