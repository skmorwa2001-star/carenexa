// CareNexa WebSocket Real-Time Gateway Client
import { state } from './state.js';

class SocketGateway {
  constructor() {
    this.ws = null;
    this.reconnectTimer = null;
  }

  connect() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/events`;

    try {
      this.ws = new WebSocket(wsUrl);

      this.ws.onopen = () => {
        console.log('[CareNexa Gateway] Connected to real-time events');
      };

      this.ws.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data);
          this.handleEvent(payload);
        } catch (e) {
          console.error('[CareNexa Gateway] Failed to parse message', e);
        }
      };

      this.ws.onclose = () => {
        console.warn('[CareNexa Gateway] WebSocket closed. Reconnecting in 3s...');
        this.reconnectTimer = setTimeout(() => this.connect(), 3000);
      };

      this.ws.onerror = (err) => {
        console.warn('[CareNexa Gateway] Socket encountered an error', err);
      };
    } catch (err) {
      console.error('[CareNexa Gateway] Failed to establish WebSocket', err);
    }
  }

  handleEvent(payload) {
    const { type, data } = payload;
    console.log('[CareNexa Event Received]', type, data);

    if (type === 'EMERGENCY_SOS_BROADCAST') {
      this.playAlarmBeep();
      state.setActiveEmergency(data);
      this.showToast(`🚨 CRITICAL EMERGENCY SOS: ${data.senior_name} needs urgent assistance!`, 'toast-emergency', 12000);
      state.emit('refresh_data', 'emergency');
    } else if (type === 'EMERGENCY_RESOLVED') {
      state.setActiveEmergency(null);
      this.showToast(`✅ Emergency for ${data.resolved_by} has been resolved: ${data.resolution_notes}`, 'toast-success');
      state.emit('refresh_data', 'emergency_resolved');
    } else if (type === 'DOSE_UPDATE') {
      this.showToast(`💊 ${data.title}`, 'toast-success');
      state.emit('refresh_data', 'doses');
    } else if (type === 'VITALS_UPDATE') {
      if (data.is_abnormal) {
        this.showToast(`⚠️ Vitals Alert: ${data.senior_name} - ${data.abnormal_reason}`, 'toast-warning', 8000);
      }
      state.emit('refresh_data', 'vitals');
    }
  }

  playAlarmBeep() {
    try {
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = 'sawtooth';
      osc.frequency.setValueAtTime(880, audioCtx.currentTime); // High pitch alarm
      gain.gain.setValueAtTime(0.3, audioCtx.currentTime);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start();
      osc.stop(audioCtx.currentTime + 0.8);
    } catch (e) {
      console.warn('[CareNexa Audio] Web Audio not available', e);
    }
  }

  showToast(message, className = 'toast-info', durationMs = 5000) {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast ${className}`;
    toast.innerHTML = `
      <div style="flex:1;">${message}</div>
      <button style="background:none;border:none;color:#fff;cursor:pointer;font-weight:700;margin-left:8px;" onclick="this.parentElement.remove()">✕</button>
    `;
    container.appendChild(toast);

    setTimeout(() => {
      if (toast.parentElement) toast.remove();
    }, durationMs);
  }
}

export const socket = new SocketGateway();
