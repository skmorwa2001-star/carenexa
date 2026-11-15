// CareNexa Typed API Client Wrapper
const API_BASE = '/api/v1';

class ApiClient {
  constructor() {
    this.token = localStorage.getItem('carenexa_token') || null;
  }

  setToken(token) {
    this.token = token;
    if (token) {
      localStorage.setItem('carenexa_token', token);
    } else {
      localStorage.removeItem('carenexa_token');
    }
  }

  async request(endpoint, options = {}) {
    const headers = {
      'Content-Type': 'application/json',
      ...(options.headers || {})
    };

    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }

    const config = {
      ...options,
      headers
    };

    try {
      const response = await fetch(`${API_BASE}${endpoint}`, config);
      if (response.status === 401) {
        console.warn('[CareNexa API] Session expired or unauthorized');
      }
      
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || 'API request failed');
      }
      return data;
    } catch (err) {
      console.error(`[CareNexa API Error] ${endpoint}:`, err);
      throw err;
    }
  }

  // Auth & Roles
  async getDemoUsers() { return this.request('/auth/demo-users'); }
  async demoSwitch(userId) {
    const res = await this.request('/auth/demo-switch', {
      method: 'POST',
      body: JSON.stringify({ user_id: userId })
    });
    if (res.access_token) this.setToken(res.access_token);
    return res;
  }
  async getMe() { return this.request('/auth/me'); }

  // Dashboard
  async getDashboardSummary(seniorId) {
    const q = seniorId ? `?senior_id=${encodeURIComponent(seniorId)}` : '';
    return this.request(`/dashboard/summary${q}`);
  }

  // SilverBox Medications
  async getMedications(seniorId) {
    const q = seniorId ? `?senior_id=${encodeURIComponent(seniorId)}` : '';
    return this.request(`/medications${q}`);
  }
  async getTodayDoses(seniorId) {
    const q = seniorId ? `?senior_id=${encodeURIComponent(seniorId)}` : '';
    return this.request(`/medications/today-doses${q}`);
  }
  async takeOrSkipDose(doseLogId, action, skipReason = null, notes = null) {
    return this.request('/medications/dose-action', {
      method: 'POST',
      body: JSON.stringify({ dose_log_id: doseLogId, action, skip_reason: skipReason, notes })
    });
  }
  async refillStock(medicationId, addedQuantity) {
    return this.request('/medications/refill', {
      method: 'POST',
      body: JSON.stringify({ medication_id: medicationId, added_quantity: parseInt(addedQuantity) })
    });
  }
  async getAdherence(seniorId) {
    const q = seniorId ? `?senior_id=${encodeURIComponent(seniorId)}` : '';
    return this.request(`/medications/adherence${q}`);
  }

  // Care360 Records & Vitals
  async getVitals(seniorId) {
    const q = seniorId ? `?senior_id=${encodeURIComponent(seniorId)}` : '';
    return this.request(`/records/vitals${q}`);
  }
  async logVitals(payload) {
    return this.request('/records/vitals', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }
  async getMedicalProfile(seniorId) {
    const q = seniorId ? `?senior_id=${encodeURIComponent(seniorId)}` : '';
    return this.request(`/records/profile-medical${q}`);
  }
  async getDocuments(seniorId) {
    const q = seniorId ? `?senior_id=${encodeURIComponent(seniorId)}` : '';
    return this.request(`/records/documents${q}`);
  }

  // FamilyLink
  async getFamilyLinks() { return this.request('/family/links'); }
  async sendFamilyInvite(payload) {
    return this.request('/family/invite', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }
  async acceptInvite(inviteCode) {
    return this.request('/family/accept', {
      method: 'POST',
      body: JSON.stringify({ invite_code: inviteCode })
    });
  }
  async updateConsent(payload) {
    return this.request('/family/consent', {
      method: 'PUT',
      body: JSON.stringify(payload)
    });
  }

  // Appointments
  async getAppointments(seniorId) {
    const q = seniorId ? `?senior_id=${encodeURIComponent(seniorId)}` : '';
    return this.request(`/appointments${q}`);
  }
  async scheduleAppointment(payload) {
    return this.request('/appointments', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  // Emergency SOS
  async triggerSOS(payload) {
    return this.request('/emergency/trigger', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }
  async getActiveEmergency() { return this.request('/emergency/active'); }
  async resolveEmergency(alertId, resolutionNotes) {
    return this.request('/emergency/resolve', {
      method: 'POST',
      body: JSON.stringify({ alert_id: alertId, resolution_notes: resolutionNotes })
    });
  }

  // AI Healthcare Assistant
  async chatAI(message, language = 'en', seniorId = null) {
    return this.request('/ai/chat', {
      method: 'POST',
      body: JSON.stringify({ message, language, senior_id: seniorId })
    });
  }
  async ocrPrescription(extractedText, seniorId = null) {
    return this.request('/ai/ocr-prescription', {
      method: 'POST',
      body: JSON.stringify({ extracted_text: extractedText, senior_id: seniorId })
    });
  }

  // Notifications
  async getNotifications() { return this.request('/notifications'); }
  async markNotificationRead(id) {
    return this.request(`/notifications/${id}/read`, { method: 'POST' });
  }

  // Admin Telemetry
  async getAdminStats() { return this.request('/admin/system-stats'); }
  async getAuditLogs() { return this.request('/admin/audit-logs'); }
}

export const api = new ApiClient();
