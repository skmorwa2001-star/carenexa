// CareNexa AI Healthcare Assistant & Prescription OCR View
import { api } from '../api.js';
import { state } from '../state.js';
import { speech } from '../speech.js';

export function renderAIAssistant(container) {
  let selectedLanguage = state.currentUser ? (state.currentUser.preferred_language || 'en') : 'en';

  container.innerHTML = `
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; margin-bottom:24px;">
      <div>
        <h2>🤖 AI Healthcare Assistant & Prescription OCR</h2>
        <p style="color:#64748b; font-size:15px; margin-top:4px;">Safe, context-aware health answers in English & Hindi, plus instant prescription parsing.</p>
      </div>
      <div style="display:flex; align-items:center; gap:10px;">
        <span style="font-size:14px; font-weight:600; color:#64748b;">Language:</span>
        <select class="form-select" id="ai-lang-select" style="width:auto; font-weight:700;">
          <option value="en" ${selectedLanguage === 'en' ? 'selected' : ''}>English</option>
          <option value="hi" ${selectedLanguage === 'hi' ? 'selected' : ''}>हिन्दी (Hindi)</option>
        </select>
      </div>
    </div>

    <!-- Safety Disclaimer Banner -->
    <div class="card" style="margin-bottom:20px; background:#fffbeb; border:1px solid #fde68a; padding:16px 20px;">
      <div style="display:flex; gap:12px; align-items:center;">
        <span style="font-size:22px;">🛡️</span>
        <div style="font-size:13px; color:#92400e; line-height:1.4;">
          <strong>Clinical Safety Guardrails Active:</strong> CareNexa AI will never modify prescribed medication dosages or independently diagnose diseases. All insights are grounded in your authorized health records.
        </div>
      </div>
    </div>

    <div class="grid-2">
      <!-- Left: Conversational Healthcare Assistant -->
      <div class="card" style="display:flex; flex-direction:column; height:580px;">
        <div class="card-header" style="border-bottom:1px solid #e2e8f0; padding-bottom:12px; margin-bottom:12px;">
          <h3 class="card-title">💬 CareNexa Health Dialogue</h3>
          <span class="badge badge-success">Online & Context-Aware</span>
        </div>

        <div id="ai-chat-messages" style="flex:1; overflow-y:auto; display:flex; flex-direction:column; gap:12px; padding:8px 4px;">
          <div style="display:flex; gap:10px; align-items:flex-start;">
            <div style="background:#eff6ff; color:#1e40af; border-radius:12px; padding:12px 16px; max-width:85%; font-size:15px; line-height:1.5;">
              Hello ${state.currentUser.full_name}! I am your CareNexa Assistant. You can ask me about medication times, food interactions, recent vitals readings, or doctor appointments in English or Hindi.
            </div>
          </div>
        </div>

        <div style="border-top:1px solid #e2e8f0; padding-top:12px; margin-top:8px;">
          <div style="display:flex; gap:8px;">
            <input type="text" id="ai-chat-input" class="form-input" placeholder="${selectedLanguage === 'hi' ? 'दवा या स्वास्थ्य के बारे में पूछें...' : 'Ask about your medicines, vitals, or schedule...'}" style="font-size:15px;">
            <button class="btn btn-primary" id="btn-send-ai-msg" style="padding:10px 18px;">
              <span>Send</span>
            </button>
            <button class="btn btn-outline" id="btn-ai-voice-input" title="Voice Speech Input" style="font-size:16px;">
              🎙️
            </button>
          </div>
        </div>
      </div>

      <!-- Right: Prescription OCR Document Parser -->
      <div class="card" style="display:flex; flex-direction:column; height:580px;">
        <div class="card-header" style="border-bottom:1px solid #e2e8f0; padding-bottom:12px; margin-bottom:12px;">
          <h3 class="card-title">📷 Prescription OCR Parser</h3>
          <span class="badge badge-info">Document Extractor</span>
        </div>

        <div style="flex:1; display:flex; flex-direction:column; gap:14px; overflow-y:auto;">
          <p style="font-size:14px; color:#475569;">
            Paste prescription text or clinical notes below to automatically extract medications, dosages, and dosing frequencies:
          </p>

          <textarea id="ocr-raw-text" class="form-textarea" style="flex:1; min-height:140px; font-family:monospace; font-size:13px;" placeholder="Dr. Aris Thorne, MD
Heart & Vascular Clinic
Rx:
1. Lisinopril 10mg - once daily morning
2. Metformin 500mg - twice daily with meals
3. Atorvastatin 20mg - at bedtime"></textarea>

          <button class="btn btn-secondary" id="btn-run-ocr" style="width:100%;">
            🔍 Extract Medications via OCR
          </button>

          <div id="ocr-results" style="display:none; border:1px solid #e2e8f0; border-radius:10px; padding:16px; background:#f8fafc;">
            <h4 style="font-size:15px; color:#0f172a; margin-bottom:8px;">Extracted Clinical Regimen:</h4>
            <div id="ocr-meds-list" style="display:flex; flex-direction:column; gap:8px;"></div>
          </div>
        </div>
      </div>
    </div>
  `;

  // Attach Event Listeners
  const input = document.getElementById('ai-chat-input');
  const btnSend = document.getElementById('btn-send-ai-msg');
  const messagesBox = document.getElementById('ai-chat-messages');
  const langSelect = document.getElementById('ai-lang-select');

  langSelect.addEventListener('change', (e) => {
    selectedLanguage = e.target.value;
    input.placeholder = selectedLanguage === 'hi' ? 'दवा या स्वास्थ्य के बारे में पूछें...' : 'Ask about your medicines, vitals, or schedule...';
  });

  const sendMessage = async () => {
    const text = input.value.trim();
    if (!text) return;
    input.value = '';

    // Append user message
    messagesBox.innerHTML += `
      <div style="display:flex; justify-content:flex-end; margin-top:6px;">
        <div style="background:#2563eb; color:#ffffff; border-radius:12px; padding:10px 16px; max-width:85%; font-size:15px;">
          ${text}
        </div>
      </div>
    `;
    messagesBox.scrollTop = messagesBox.scrollHeight;

    // Loading indicator
    const loadingId = 'loading-' + Date.now();
    messagesBox.innerHTML += `
      <div id="${loadingId}" style="display:flex; gap:10px; align-items:flex-start;">
        <div style="background:#eff6ff; color:#1e40af; border-radius:12px; padding:10px 16px; font-size:14px;">
          Thinking with authorized medical context...
        </div>
      </div>
    `;
    messagesBox.scrollTop = messagesBox.scrollHeight;

    try {
      const res = await api.chatAI(text, selectedLanguage, state.selectedSeniorId);
      const loadingEl = document.getElementById(loadingId);
      if (loadingEl) loadingEl.remove();

      messagesBox.innerHTML += `
        <div style="display:flex; gap:10px; align-items:flex-start; margin-top:8px;">
          <div style="background:${res.safety_alert ? '#fee2e2' : '#eff6ff'}; color:${res.safety_alert ? '#991b1b' : '#1e40af'}; border:1px solid ${res.safety_alert ? '#fca5a5' : '#bfdbfe'}; border-radius:12px; padding:14px 18px; max-width:90%; font-size:15px; line-height:1.5;">
            <div style="white-space:pre-wrap;">${res.reply}</div>
            <button class="btn-speech" style="margin-top:10px; font-size:12px; padding:4px 10px;" onclick="window.CareNexa.speakText('${res.reply.replace(/'/g, "\\'")}', '${res.language}')">
              🔊 Read Aloud
            </button>
          </div>
        </div>
      `;
      messagesBox.scrollTop = messagesBox.scrollHeight;

      // Automatically speak in Senior Mode
      if (state.seniorMode) {
        speech.speak(res.reply, res.language);
      }
    } catch (err) {
      const loadingEl = document.getElementById(loadingId);
      if (loadingEl) loadingEl.remove();
      messagesBox.innerHTML += `<div style="color:#dc2626; padding:8px;">Error: ${err.message}</div>`;
    }
  };

  btnSend.addEventListener('click', sendMessage);
  input.addEventListener('keypress', (e) => { if (e.key === 'Enter') sendMessage(); });

  // Web Speech recognition for voice input
  const voiceBtn = document.getElementById('btn-ai-voice-input');
  voiceBtn.addEventListener('click', () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      alert('Speech recognition is not supported in this browser. Please type your query.');
      return;
    }
    const recognition = new SpeechRec();
    recognition.lang = selectedLanguage === 'hi' ? 'hi-IN' : 'en-US';
    recognition.start();
    voiceBtn.innerText = '🔴 Listening...';

    recognition.onresult = (event) => {
      input.value = event.results[0][0].transcript;
      voiceBtn.innerText = '🎙️';
      sendMessage();
    };
    recognition.onerror = () => { voiceBtn.innerText = '🎙️'; };
    recognition.onend = () => { voiceBtn.innerText = '🎙️'; };
  });

  // OCR Extraction Handler
  const btnOcr = document.getElementById('btn-run-ocr');
  btnOcr.addEventListener('click', async () => {
    const raw = document.getElementById('ocr-raw-text').value;
    try {
      const parsed = await api.ocrPrescription(raw, state.selectedSeniorId);
      const resContainer = document.getElementById('ocr-results');
      const medsList = document.getElementById('ocr-meds-list');
      resContainer.style.display = 'block';

      medsList.innerHTML = `
        <div style="font-size:13px; color:#1e40af; margin-bottom:6px;">
          Detected Prescribing Doctor: <strong>${parsed.doctor_name}</strong> (Confidence: ${(parsed.confidence_score * 100)}%)
        </div>
        ${parsed.medications_detected.map(m => `
          <div style="background:#ffffff; border:1px solid #cbd5e1; border-radius:8px; padding:10px 14px; display:flex; justify-content:space-between; align-items:center;">
            <div>
              <strong style="color:#0f172a; font-size:15px;">${m.name}</strong> <span style="color:#2563eb;">${m.dosage}</span>
              <div style="font-size:13px; color:#64748b;">${m.frequency} - ${m.instructions}</div>
            </div>
            <span class="badge badge-success">Parsed</span>
          </div>
        `).join('')}
      `;
    } catch (err) {
      alert('OCR extraction failed: ' + err.message);
    }
  });
}
