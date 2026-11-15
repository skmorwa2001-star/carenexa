(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  /* ---------- Translations ----------
     Reviewed by a native speaker before clinical use is recommended. */
  const STR = {
    en: {
      skip: "Skip to main content", language: "Language", sign_in: "Sign in", username: "Username", password: "Password",
      sign_in_btn: "Sign in", sign_out: "Sign out",
      session_note: "For your security, you are signed out 30 minutes after signing in. Forgot your password? Ask your care coordinator to reset it.",
      demo_title: "Try a demo account", demo_note: "Demo accounts use sample data. Each button signs in as that role on the server.",
      demo_senior: "Senior · Margaret", demo_family: "Family · Sarah", demo_caretaker: "Caretaker · Priya", demo_doctor: "Doctor · Dr. Patel",
      footer_note: "AI suggestions support, but do not replace, the judgment of families, caretakers, and doctors.",
      role_senior: "Senior", role_family: "Family", role_caretaker: "Caretaker", role_doctor: "Doctor",
      patients: "Patients", search_label: "Search by name or room", no_match: "No patients match your search.", back_all: "← All patients",
      years: "{0} years", stable: "Stable", needs_review: "Needs review",
      vital_signs: "Vital signs", blood_pressure: "Blood pressure", heart_rate: "Heart rate", oxygen: "Oxygen (SpO₂)", adherence: "Medicine adherence",
      medicines_today: "Medicines today", daily_tasks: "Daily tasks", taken: "Taken", not_yet: "Not yet", done: "Done", to_do: "To do",
      new_task: "New task", add_task: "Add task", type_task: "Type the task first.", task_added: "Task added.", task_updated: "Task updated.",
      medicine_updated: "Medicine updated.",
      clinical_notes: "Clinical notes", no_notes: "No notes yet.", add_note: "Add a note", save_note: "Save note",
      write_note: "Write the note first.", note_saved: "Note saved.",
      message_team: "Message the care team", your_message: "Your message", send_message: "Send message",
      speak_message: "Speak a message", listening: "Listening… speak now.", review_message: "Check your message, then send it.",
      write_message: "Write a message first.", message_sent: "Message sent to the care team.",
      recent_activity: "Recent activity", nothing_yet: "Nothing yet.",
      good_morning: "Good morning, {0}.", read_aloud: "Read my day aloud",
      speak_intro: "Good morning, {0}. Here are today's medicines.", speak_item: "{0}, at {1}, {2}.",
      sos_title: "Emergency help", sos_help: "Press the SOS button if you need help right away. Your family and care team will be alerted.",
      sos_button: "SOS · Get help now", sos_confirm_q: "Send an emergency alert to your family and care team now?",
      sos_confirm_btn: "Yes, send SOS", sos_cancel: "Cancel", sos_sent: "Alert sent. Your family and care team have been notified.",
      call_emergency: "Call emergency number {0}", active_alerts: "Active alerts", acknowledge: "I have seen this",
      acknowledged_by: "Seen by {0}", raised_by: "Raised by {0}", sos_none: "No alerts.",
      no_voice: "Voice input is not supported in this browser. Please type your message.",
      no_speech: "Read-aloud is not supported in this browser.", voice_error: "Voice input did not work. Please try again or type your message.",
      session_ended: "Your session has ended for your security. Please sign in again.", signed_out: "You have signed out.",
      cannot_reach: "Cannot reach CareNexa. Check your connection and try again.", generic_error: "Something went wrong. Please try again.",
      enter_creds: "Enter your username and password.", fill_form: "Please check the form and try again."
    },
    hi: {
      skip: "मुख्य सामग्री पर जाएँ", language: "भाषा", sign_in: "साइन इन करें", username: "उपयोगकर्ता नाम", password: "पासवर्ड",
      sign_in_btn: "साइन इन करें", sign_out: "साइन आउट",
      session_note: "आपकी सुरक्षा के लिए, साइन इन करने के 30 मिनट बाद आप अपने-आप साइन आउट हो जाएँगे। पासवर्ड भूल गए? अपने देखभाल समन्वयक से रीसेट करवाएँ।",
      demo_title: "डेमो खाता आज़माएँ", demo_note: "डेमो खाते नमूना डेटा इस्तेमाल करते हैं। हर बटन सर्वर पर उस भूमिका से साइन इन करता है।",
      demo_senior: "वरिष्ठ · मार्गरेट", demo_family: "परिवार · सारा", demo_caretaker: "देखभालकर्ता · प्रिया", demo_doctor: "डॉक्टर · डॉ. पटेल",
      footer_note: "AI सुझाव सहायता करते हैं, पर परिवार, देखभालकर्ता और डॉक्टर के निर्णय का स्थान नहीं लेते।",
      role_senior: "वरिष्ठ", role_family: "परिवार", role_caretaker: "देखभालकर्ता", role_doctor: "डॉक्टर",
      patients: "मरीज़", search_label: "नाम या कमरे से खोजें", no_match: "आपकी खोज से कोई मरीज़ मेल नहीं खाता।", back_all: "← सभी मरीज़",
      years: "{0} वर्ष", stable: "स्थिर", needs_review: "जाँच ज़रूरी",
      vital_signs: "स्वास्थ्य संकेत", blood_pressure: "रक्तचाप", heart_rate: "हृदय गति", oxygen: "ऑक्सीजन (SpO₂)", adherence: "दवा लेने की नियमितता",
      medicines_today: "आज की दवाइयाँ", daily_tasks: "रोज़ के काम", taken: "ले ली", not_yet: "अभी नहीं", done: "हो गया", to_do: "करना है",
      new_task: "नया काम", add_task: "काम जोड़ें", type_task: "पहले काम लिखें।", task_added: "काम जोड़ा गया।", task_updated: "काम अपडेट हुआ।",
      medicine_updated: "दवा अपडेट हुई।",
      clinical_notes: "चिकित्सा नोट्स", no_notes: "अभी कोई नोट नहीं।", add_note: "नोट जोड़ें", save_note: "नोट सहेजें",
      write_note: "पहले नोट लिखें।", note_saved: "नोट सहेजा गया।",
      message_team: "देखभाल टीम को संदेश भेजें", your_message: "आपका संदेश", send_message: "संदेश भेजें",
      speak_message: "बोलकर संदेश दें", listening: "सुन रहे हैं… अब बोलें।", review_message: "अपना संदेश जाँचें, फिर भेजें।",
      write_message: "पहले संदेश लिखें।", message_sent: "देखभाल टीम को संदेश भेजा गया।",
      recent_activity: "हाल की गतिविधि", nothing_yet: "अभी कुछ नहीं।",
      good_morning: "सुप्रभात, {0}।", read_aloud: "मेरा दिन ज़ोर से पढ़ें",
      speak_intro: "सुप्रभात, {0}। आज की दवाइयाँ ये हैं।", speak_item: "{0}, {1} बजे, {2}।",
      sos_title: "आपातकालीन सहायता", sos_help: "तुरंत मदद चाहिए तो SOS बटन दबाएँ। आपके परिवार और देखभाल टीम को सूचना मिलेगी।",
      sos_button: "SOS · अभी मदद लें", sos_confirm_q: "अभी अपने परिवार और देखभाल टीम को आपातकालीन सूचना भेजें?",
      sos_confirm_btn: "हाँ, SOS भेजें", sos_cancel: "रद्द करें", sos_sent: "सूचना भेजी गई। आपके परिवार और देखभाल टीम को बता दिया गया है।",
      call_emergency: "आपातकालीन नंबर {0} पर कॉल करें", active_alerts: "सक्रिय सूचनाएँ", acknowledge: "मैंने देख लिया है",
      acknowledged_by: "{0} ने देखा", raised_by: "{0} ने भेजा", sos_none: "कोई सूचना नहीं।",
      no_voice: "इस ब्राउज़र में आवाज़ से लिखना समर्थित नहीं है। कृपया संदेश टाइप करें।",
      no_speech: "इस ब्राउज़र में ज़ोर से पढ़ना समर्थित नहीं है।", voice_error: "आवाज़ से लिखना काम नहीं किया। फिर से कोशिश करें या टाइप करें।",
      session_ended: "आपकी सुरक्षा के लिए आपका सत्र समाप्त हो गया है। कृपया फिर से साइन इन करें।", signed_out: "आप साइन आउट हो गए हैं।",
      cannot_reach: "CareNexa तक नहीं पहुँच सकते। अपना कनेक्शन जाँचें और फिर कोशिश करें।", generic_error: "कुछ गड़बड़ हो गई। कृपया फिर कोशिश करें।",
      enter_creds: "अपना उपयोगकर्ता नाम और पासवर्ड लिखें।", fill_form: "फ़ॉर्म जाँचें और फिर कोशिश करें।"
    },
    es: {
      skip: "Ir al contenido principal", language: "Idioma", sign_in: "Iniciar sesión", username: "Usuario", password: "Contraseña",
      sign_in_btn: "Iniciar sesión", sign_out: "Cerrar sesión",
      session_note: "Por su seguridad, la sesión se cierra 30 minutos después de iniciarla. ¿Olvidó la contraseña? Pida a su coordinador de cuidados que la restablezca.",
      demo_title: "Pruebe una cuenta de demostración", demo_note: "Las cuentas de demostración usan datos de ejemplo. Cada botón inicia sesión en el servidor con ese rol.",
      demo_senior: "Persona mayor · Margaret", demo_family: "Familia · Sarah", demo_caretaker: "Cuidadora · Priya", demo_doctor: "Médico · Dr. Patel",
      footer_note: "Las sugerencias de IA apoyan, pero no reemplazan, el criterio de familias, cuidadores y médicos.",
      role_senior: "Persona mayor", role_family: "Familia", role_caretaker: "Cuidador", role_doctor: "Médico",
      patients: "Pacientes", search_label: "Buscar por nombre o habitación", no_match: "Ningún paciente coincide con la búsqueda.", back_all: "← Todos los pacientes",
      years: "{0} años", stable: "Estable", needs_review: "Requiere revisión",
      vital_signs: "Signos vitales", blood_pressure: "Presión arterial", heart_rate: "Frecuencia cardíaca", oxygen: "Oxígeno (SpO₂)", adherence: "Cumplimiento de medicación",
      medicines_today: "Medicinas de hoy", daily_tasks: "Tareas diarias", taken: "Tomada", not_yet: "Aún no", done: "Hecho", to_do: "Pendiente",
      new_task: "Nueva tarea", add_task: "Añadir tarea", type_task: "Escriba primero la tarea.", task_added: "Tarea añadida.", task_updated: "Tarea actualizada.",
      medicine_updated: "Medicina actualizada.",
      clinical_notes: "Notas clínicas", no_notes: "Aún no hay notas.", add_note: "Añadir una nota", save_note: "Guardar nota",
      write_note: "Escriba primero la nota.", note_saved: "Nota guardada.",
      message_team: "Mensaje al equipo de cuidado", your_message: "Su mensaje", send_message: "Enviar mensaje",
      speak_message: "Dictar un mensaje", listening: "Escuchando… hable ahora.", review_message: "Revise su mensaje y luego envíelo.",
      write_message: "Escriba primero un mensaje.", message_sent: "Mensaje enviado al equipo de cuidado.",
      recent_activity: "Actividad reciente", nothing_yet: "Aún no hay nada.",
      good_morning: "Buenos días, {0}.", read_aloud: "Leer mi día en voz alta",
      speak_intro: "Buenos días, {0}. Estas son las medicinas de hoy.", speak_item: "{0}, a las {1}, {2}.",
      sos_title: "Ayuda de emergencia", sos_help: "Pulse el botón SOS si necesita ayuda ya. Su familia y su equipo de cuidado recibirán un aviso.",
      sos_button: "SOS · Pedir ayuda ya", sos_confirm_q: "¿Enviar ahora una alerta de emergencia a su familia y a su equipo de cuidado?",
      sos_confirm_btn: "Sí, enviar SOS", sos_cancel: "Cancelar", sos_sent: "Alerta enviada. Su familia y su equipo de cuidado han sido avisados.",
      call_emergency: "Llamar al número de emergencias {0}", active_alerts: "Alertas activas", acknowledge: "Lo he visto",
      acknowledged_by: "Visto por {0}", raised_by: "Enviado por {0}", sos_none: "No hay alertas.",
      no_voice: "La entrada por voz no es compatible con este navegador. Escriba su mensaje.",
      no_speech: "La lectura en voz alta no es compatible con este navegador.", voice_error: "La entrada por voz no funcionó. Inténtelo de nuevo o escriba el mensaje.",
      session_ended: "Su sesión ha terminado por seguridad. Inicie sesión de nuevo.", signed_out: "Ha cerrado sesión.",
      cannot_reach: "No se puede conectar con CareNexa. Revise su conexión e inténtelo de nuevo.", generic_error: "Algo salió mal. Inténtelo de nuevo.",
      enter_creds: "Escriba su usuario y contraseña.", fill_form: "Revise el formulario e inténtelo de nuevo."
    }
  };

  const LANG_TAG = { en: "en-IN", hi: "hi-IN", es: "es-ES" };
  const S = { lang: "en", token: null, user: null, patients: [], open: null, detail: null, q: "", demo: false, emergency: "112", sosConfirm: false };

  const t = (key, ...args) => {
    let s = (STR[S.lang] && STR[S.lang][key]) || STR.en[key] || key;
    args.forEach((a, i) => { s = s.replace("{" + i + "}", a); });
    return s;
  };

  // Mirrors the server-side permissions. The server is the real check.
  const CAN = {
    toggle_med: ["senior", "caretaker"],
    toggle_task: ["caretaker"],
    add_task: ["caretaker"],
    add_note: ["doctor", "caretaker"],
    send_message: ["family", "senior"],
    raise_sos: ["senior"],
    ack_sos: ["family", "caretaker", "doctor"],
  };
  const can = (action) => Boolean(S.user) && CAN[action].includes(S.user.role);

  class SessionError extends Error {}

  function notice(text, kind = "") {
    const n = $("notice");
    n.textContent = text;
    n.className = "notice " + kind;
  }

  function applyStatic() {
    document.documentElement.lang = S.lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    $("lang").value = S.lang;
  }

  async function api(path, { method = "GET", json } = {}) {
    const headers = {};
    if (json !== undefined) headers["Content-Type"] = "application/json";
    if (S.token) headers["Authorization"] = "Bearer " + S.token;

    let res;
    try {
      res = await fetch(path, {
        method, headers,
        body: json !== undefined ? JSON.stringify(json) : undefined,
        credentials: "same-origin",
        cache: "no-store",
      });
    } catch (e) {
      throw new Error(t("cannot_reach"));
    }

    if (res.status === 401 && path !== "/api/auth/login") {
      signOut(t("session_ended"), "bad");
      throw new SessionError();
    }

    let data = null;
    try { data = await res.json(); } catch (e) { data = null; }

    if (!res.ok) {
      if (data && typeof data.detail === "string") throw new Error(data.detail);
      throw new Error(res.status === 422 ? t("fill_form") : t("generic_error"));
    }
    return data;
  }

  function handleError(err) {
    if (!(err instanceof SessionError)) notice(err.message, "bad");
  }

  /* ---------- Language ---------- */

  $("lang").addEventListener("change", (e) => {
    S.lang = e.target.value;
    applyStatic();
    if (S.user) {
      $("who").textContent = `${S.user.name} · ${t("role_" + S.user.role)}`;
      if (S.open && S.detail) renderDetail(); else renderList();
    }
  });

  /* ---------- Sign in and out ---------- */

  $("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const username = $("user").value.trim();
    const password = $("pass").value;
    if (!username || !password) { notice(t("enter_creds"), "bad"); return; }
    $("login-submit").disabled = true;
    try {
      const d = await api("/api/auth/login", { method: "POST", json: { username, password } });
      $("pass").value = "";
      await startSession(d);
    } catch (err) {
      handleError(err);
      $("pass").value = "";
      $("pass").focus();
    } finally {
      $("login-submit").disabled = false;
    }
  });

  async function startSession(d) {
    S.token = d.access_token;
    S.user = { role: d.role, name: d.full_name };
    notice("", "");
    await enterApp();
  }

  function signOut(message = t("signed_out"), kind = "ok") {
    S.token = null; S.user = null; S.patients = []; S.detail = null; S.open = null; S.q = ""; S.sosConfirm = false;
    $("app-view").innerHTML = "";
    $("app-view").hidden = true;
    $("login-view").hidden = false;
    $("session").hidden = true;
    notice(message, kind);
    $("user").focus();
  }

  $("signout").addEventListener("click", () => signOut());

  async function enterApp() {
    $("login-view").hidden = true;
    $("app-view").hidden = false;
    $("session").hidden = false;
    $("who").textContent = `${S.user.name} · ${t("role_" + S.user.role)}`;
    S.patients = await api("/api/patients");
    if (S.patients.length === 1) await openPatient(S.patients[0].id);
    else renderList();
    $("app-view").focus();
  }

  $("demo-panel").addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-demo]");
    if (!btn) return;
    btn.disabled = true;
    try {
      const d = await api(`/api/demo/login/${encodeURIComponent(btn.dataset.demo)}`, { method: "POST" });
      await startSession(d);
    } catch (err) {
      handleError(err);
    } finally {
      btn.disabled = false;
    }
  });

  api("/api/config")
    .then((c) => { S.demo = c.demo; S.emergency = c.emergency_number || "112"; $("demo-panel").hidden = !c.demo; })
    .catch(() => { $("demo-panel").hidden = true; });

  /* ---------- Voice ---------- */

  function speak(text) {
    if (!("speechSynthesis" in window)) { notice(t("no_speech"), "bad"); return; }
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = LANG_TAG[S.lang];
    u.rate = 0.9;
    speechSynthesis.speak(u);
  }

  function readMyDay() {
    const d = S.detail;
    const first = d.patient.name.split(" ")[0];
    const parts = [t("speak_intro", first)];
    d.meds.forEach((m) => parts.push(t("speak_item", m.name, m.time_label, m.taken ? t("taken") : t("not_yet"))));
    speak(parts.join(" "));
  }

  function dictate(targetId) {
    const R = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!R) { notice(t("no_voice"), "bad"); return; }
    const rec = new R();
    rec.lang = LANG_TAG[S.lang];
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    notice(t("listening"), "");
    rec.onresult = (e) => {
      const text = e.results[0][0].transcript;
      const el = $(targetId);
      el.value = (el.value ? el.value + " " : "") + text;
      notice(t("review_message"), "ok");
    };
    rec.onerror = () => notice(t("voice_error"), "bad");
    rec.start();
  }

  /* ---------- Views ---------- */

  const badge = (status) =>
    status === "stable"
      ? `<span class="badge ok">${t("stable")}</span>`
      : `<span class="badge warn">${t("needs_review")}</span>`;

  function renderList() {
    S.open = null;
    const q = S.q.toLowerCase();
    const rows = S.patients.filter((p) => !q || (p.name + " " + p.room).toLowerCase().includes(q));
    $("app-view").innerHTML = `
      <section class="panel">
        <h2>${t("patients")}</h2>
        <label for="search">${t("search_label")}</label>
        <input id="search" type="search" value="${esc(S.q)}" autocomplete="off">
        <ul class="cards" style="margin-top:16px">
          ${rows.map((p) => `
            <li><button class="card-btn" type="button" data-open="${p.id}">
              <strong>${esc(p.name)}</strong>
              <span class="muted">${esc(p.room)} · ${esc(t("years", p.age))}</span>
              ${badge(p.status)}
            </button></li>`).join("") || `<li class="muted">${t("no_match")}</li>`}
        </ul>
      </section>`;
    $("search").addEventListener("input", (e) => {
      S.q = e.target.value;
      const pos = e.target.selectionStart;
      renderList();
      const s = $("search");
      s.focus();
      s.setSelectionRange(pos, pos);
    });
  }

  async function openPatient(id) {
    S.open = id;
    S.sosConfirm = false;
    S.detail = await api(`/api/patients/${id}`);
    renderDetail();
  }

  function renderDetail() {
    const { patient: p, meds, tasks, notes, activity, alerts } = S.detail;
    const senior = S.user.role === "senior";
    const back = S.patients.length > 1 ? `<button class="btn" type="button" data-back>${t("back_all")}</button>` : "";

    const medItems = meds.map((m) => {
      const label = `<span>${esc(m.name)} · ${esc(m.time_label)}</span><span>${m.taken ? t("taken") : t("not_yet")}</span>`;
      return can("toggle_med")
        ? `<li><button class="row-btn" type="button" data-med="${m.id}" aria-pressed="${m.taken ? "true" : "false"}">${label}</button></li>`
        : `<li class="row">${label}</li>`;
    }).join("");

    const taskItems = tasks.map((task) => {
      const label = `<span>${esc(task.text)}</span><span>${task.done ? t("done") : t("to_do")}</span>`;
      return can("toggle_task")
        ? `<li><button class="row-btn" type="button" data-task="${task.id}" aria-pressed="${task.done ? "true" : "false"}">${label}</button></li>`
        : `<li class="row">${label}</li>`;
    }).join("");

    // Open alerts are shown to the people who can acknowledge them.
    const open = alerts.filter((a) => !a.acknowledged_at);
    const alertBlock = !senior && open.length ? `
      <section class="panel alert" role="alert" aria-labelledby="alerts-h">
        <h3 id="alerts-h">${t("active_alerts")}</h3>
        <ul class="plain list">
          ${open.map((a) => `
            <li class="alert-item">
              <div><strong>${esc(a.message)}</strong><br><span class="muted">${esc(t("raised_by", a.raised_by || ""))} · ${esc(a.created_at.slice(11, 16))}</span></div>
              ${can("ack_sos") ? `<button class="btn primary" type="button" data-ack="${a.id}">${t("acknowledge")}</button>` : ""}
            </li>`).join("")}
        </ul>
      </section>` : "";

    const sosBlock = senior ? `
      <section class="panel sos">
        <h3>${t("sos_title")}</h3>
        <p>${t("sos_help")}</p>
        ${S.sosConfirm ? `
          <p><strong>${t("sos_confirm_q")}</strong></p>
          <div class="row-tools">
            <button class="sos-btn" type="button" data-sos-send>${t("sos_confirm_btn")}</button>
            <button class="btn xl" type="button" data-sos-cancel>${t("sos_cancel")}</button>
          </div>` : `
          <button class="sos-btn" type="button" data-sos-ask>${t("sos_button")}</button>`}
        <a class="btn call-btn" href="tel:${esc(S.emergency)}">${t("call_emergency", esc(S.emergency))}</a>
      </section>` : "";

    const vitals = senior ? "" : `
      <section class="panel">
        <h3>${t("vital_signs")}</h3>
        <div>
          <p>${t("blood_pressure")}: <strong>${esc(p.bp)} mmHg</strong></p>
          <p>${t("heart_rate")}: <strong>${p.hr} bpm</strong></p>
          <p>${t("oxygen")}: <strong>${p.spo2}%</strong></p>
          <p>${t("adherence")}: <strong>${p.adherence}%</strong></p>
        </div>
      </section>`;

    const addTask = can("add_task") ? `
      <form id="task-form" class="inline">
        <label for="task-text" class="sr">${t("new_task")}</label>
        <input id="task-text" type="text" maxlength="2000" placeholder="${t("new_task")}">
        <button class="btn primary" type="submit">${t("add_task")}</button>
      </form>` : "";

    const notesBlock = notes ? `
      <section class="panel">
        <h3>${t("clinical_notes")}</h3>
        <ul class="plain feed">
          ${notes.map((n) => `<li><strong>${esc(n.author)}</strong> <span class="muted">${esc(n.created_at.slice(0, 16).replace("T", " "))}</span><br>${esc(n.text)}</li>`).join("") || `<li class="muted">${t("no_notes")}</li>`}
        </ul>
        ${can("add_note") ? `
          <form id="note-form" style="margin-top:14px">
            <label for="note-text">${t("add_note")}</label>
            <textarea id="note-text" maxlength="2000"></textarea>
            <button class="btn primary" type="submit" style="margin-top:10px">${t("save_note")}</button>
          </form>` : ""}
      </section>` : "";

    const messageBlock = can("send_message") ? `
      <section class="panel">
        <h3>${t("message_team")}</h3>
        <form id="msg-form">
          <label for="msg-text">${t("your_message")}</label>
          <textarea id="msg-text" maxlength="2000"></textarea>
          <div class="row-tools" style="margin-top:10px">
            <button class="btn primary" type="submit">${t("send_message")}</button>
            <button class="btn" type="button" data-dictate="msg-text">${t("speak_message")}</button>
          </div>
        </form>
      </section>` : "";

    const myAlerts = senior && alerts.length ? `
      <section class="panel">
        <h3>${t("active_alerts")}</h3>
        <ul class="plain feed">
          ${alerts.slice(0, 5).map((a) => `<li>${esc(a.message)} <span class="muted">${a.acknowledged_by ? esc(t("acknowledged_by", a.acknowledged_by)) : ""}</span></li>`).join("")}
        </ul>
      </section>` : "";

    $("app-view").innerHTML = `
      ${back}
      ${alertBlock}
      <section class="panel">
        <h2 tabindex="-1" id="patient-h">${esc(p.name)}</h2>
        <p class="muted">${esc(t("years", p.age))} · ${esc(p.room)}</p>
        ${senior ? `<p class="big-text">${t("good_morning", esc(p.name.split(" ")[0]))}</p>` : badge(p.status)}
      </section>
      ${sosBlock}
      ${vitals}
      <div class="grid">
        <section class="panel">
          <div class="row-tools" style="justify-content:space-between">
            <h3>${t("medicines_today")}</h3>
            ${senior ? `<button class="btn" type="button" data-speak>${t("read_aloud")}</button>` : ""}
          </div>
          <ul class="plain list">${medItems}</ul>
        </section>
        <section class="panel">
          <h3>${t("daily_tasks")}</h3>
          <ul class="plain list">${taskItems}</ul>
          ${addTask}
        </section>
      </div>
      ${myAlerts}
      ${notesBlock}
      ${messageBlock}
      <section class="panel">
        <h3>${t("recent_activity")}</h3>
        <ol class="plain feed">
          ${activity.map((a) => `<li><time>${esc(a.created_at.slice(11, 16))}</time>${esc(a.text)} <span class="muted">(${esc(a.actor)})</span></li>`).join("") || `<li class="muted">${t("nothing_yet")}</li>`}
        </ol>
      </section>`;
    $("patient-h").focus();
  }

  /* ---------- Actions ---------- */

  async function act(path, opts, okText) {
    try {
      await api(path, opts);
      notice(okText, "ok");
      await openPatient(S.open);
    } catch (err) {
      handleError(err);
    }
  }

  $("app-view").addEventListener("click", (e) => {
    const target = (sel) => e.target.closest(sel);

    const open = target("[data-open]");
    if (open) { openPatient(Number(open.dataset.open)).catch(handleError); return; }
    if (target("[data-back]")) { renderList(); return; }

    const med = target("[data-med]");
    if (med) { act(`/api/patients/${S.open}/meds/${med.dataset.med}/toggle`, { method: "POST" }, t("medicine_updated")); return; }

    const task = target("[data-task]");
    if (task) { act(`/api/patients/${S.open}/tasks/${task.dataset.task}/toggle`, { method: "POST" }, t("task_updated")); return; }

    const ack = target("[data-ack]");
    if (ack) { act(`/api/alerts/${ack.dataset.ack}/acknowledge`, { method: "POST" }, t("acknowledged_by", S.user.name)); return; }

    if (target("[data-sos-ask]")) { S.sosConfirm = true; renderDetail(); $("app-view").querySelector("[data-sos-send]")?.focus(); return; }
    if (target("[data-sos-cancel]")) { S.sosConfirm = false; renderDetail(); return; }
    if (target("[data-sos-send]")) {
      S.sosConfirm = false;
      act(`/api/patients/${S.open}/sos`, { method: "POST" }, t("sos_sent"));
      return;
    }

    if (target("[data-speak]")) { readMyDay(); return; }

    const dict = target("[data-dictate]");
    if (dict) { dictate(dict.dataset.dictate); }
  });

  $("app-view").addEventListener("submit", (e) => {
    e.preventDefault();
    const form = e.target;
    if (form.id === "task-form") {
      const text = $("task-text").value.trim();
      if (!text) { notice(t("type_task"), "bad"); return; }
      act(`/api/patients/${S.open}/tasks`, { method: "POST", json: { text } }, t("task_added"));
    } else if (form.id === "note-form") {
      const text = $("note-text").value.trim();
      if (!text) { notice(t("write_note"), "bad"); return; }
      act(`/api/patients/${S.open}/notes`, { method: "POST", json: { text } }, t("note_saved"));
    } else if (form.id === "msg-form") {
      const text = $("msg-text").value.trim();
      if (!text) { notice(t("write_message"), "bad"); return; }
      act(`/api/patients/${S.open}/messages`, { method: "POST", json: { text } }, t("message_sent"));
    }
  });

  applyStatic();
})();
