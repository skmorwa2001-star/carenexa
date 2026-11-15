// CareNexa Global Client State & Event Bus
class StateStore {
  constructor() {
    this.currentUser = null;
    this.demoUsers = [];
    this.activeTab = 'dashboard';
    this.selectedSeniorId = null;
    this.seniorMode = localStorage.getItem('carenexa_senior_mode') === 'true';
    this.activeEmergency = null;
    this.notifications = [];
    this.listeners = {};
  }

  setCurrentUser(user) {
    this.currentUser = user;
    if (user && user.role === 'SENIOR') {
      this.setSeniorMode(true);
      this.selectedSeniorId = user.id;
    } else {
      this.setSeniorMode(false);
    }
    this.emit('user_changed', user);
  }

  setSeniorMode(enabled) {
    this.seniorMode = enabled;
    localStorage.setItem('carenexa_senior_mode', enabled);
    if (enabled) {
      document.body.classList.add('senior-mode');
    } else {
      document.body.classList.remove('senior-mode');
    }
    this.emit('senior_mode_changed', enabled);
  }

  setActiveTab(tab) {
    this.activeTab = tab;
    this.emit('tab_changed', tab);
  }

  setSelectedSenior(seniorId) {
    this.selectedSeniorId = seniorId;
    this.emit('senior_selected', seniorId);
  }

  setActiveEmergency(alert) {
    this.activeEmergency = alert;
    this.emit('emergency_changed', alert);
  }

  on(event, callback) {
    if (!this.listeners[event]) this.listeners[event] = [];
    this.listeners[event].push(callback);
  }

  emit(event, data) {
    if (this.listeners[event]) {
      this.listeners[event].forEach(cb => cb(data));
    }
  }
}

export const state = new StateStore();
