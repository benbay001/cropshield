import { useState, useEffect } from 'react';
import translations from './i18n';

let _listeners = [];
let _currentLang = (() => {
  try {
    const u = JSON.parse(localStorage.getItem('user'));
    return u?.language || 'fr';
  } catch { return 'fr'; }
})();

function notifyAll() {
  _listeners.forEach(fn => fn());
}

export function setGlobalLang(lang) {
  _currentLang = lang;
  notifyAll();
}

export function useT() {
  const [, setTick] = useState(0);

  useEffect(() => {
    const listener = () => setTick(t => t + 1);
    _listeners.push(listener);
    return () => { _listeners = _listeners.filter(f => f !== listener); };
  }, []);

  const lang = (() => {
    try {
      const u = JSON.parse(localStorage.getItem('user'));
      return u?.language || 'fr';
    } catch { return 'fr'; }
  })();

  const t = (key) => translations[lang]?.[key] || translations['fr']?.[key] || key;
  return { t, lang };
}
