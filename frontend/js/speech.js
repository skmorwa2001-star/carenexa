// CareNexa Web Speech API Service (English & Hindi)
class SpeechService {
  constructor() {
    this.synth = window.speechSynthesis || null;
    this.isSupported = !!this.synth;
  }

  speak(text, lang = 'en') {
    if (!this.isSupported || !text) {
      console.warn('[CareNexa Speech] Speech synthesis unavailable in this browser');
      return;
    }

    // Cancel any ongoing utterance
    this.synth.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 0.9; // Slightly slower, clearer cadence for elderly listeners
    utterance.pitch = 1.0;

    // Language mapping
    if (lang === 'hi' || /[\u0900-\u097F]/.test(text)) {
      utterance.lang = 'hi-IN';
    } else {
      utterance.lang = 'en-US';
    }

    // Attempt to pick a natural voice if available
    const voices = this.synth.getVoices();
    const matchingVoice = voices.find(v => v.lang.startsWith(utterance.lang.slice(0, 2)));
    if (matchingVoice) {
      utterance.voice = matchingVoice;
    }

    this.synth.speak(utterance);
  }

  stop() {
    if (this.synth) this.synth.cancel();
  }
}

export const speech = new SpeechService();
