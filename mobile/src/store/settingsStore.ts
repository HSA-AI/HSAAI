import { create } from 'zustand';

interface SettingsState {
  apiBaseUrl: string;
  isRTL: boolean;
  theme: 'dark' | 'light';
  language: 'ar' | 'en';
  autoSync: boolean;
  wifiOnly: boolean;
  setDarkMode: (enabled: boolean) => void;
  setAutoSync: (enabled: boolean) => void;
  setWifiOnly: (enabled: boolean) => void;
  setApiBaseUrl: (url: string) => void;
  setLanguage: (lang: 'ar' | 'en') => void;
}

export const useSettingsStore = create<SettingsState>((set) => ({
  apiBaseUrl: 'http://hsaai.local:8080',
  isRTL: true,
  theme: 'dark',
  language: 'ar',
  autoSync: true,
  wifiOnly: false,
  setDarkMode: (enabled) => set({ theme: enabled ? 'dark' : 'light' }),
  setAutoSync: (enabled) => set({ autoSync: enabled }),
  setWifiOnly: (enabled) => set({ wifiOnly: enabled }),

  setApiBaseUrl: (url) => set({ apiBaseUrl: url }),
  setLanguage: (lang) => set({ language: lang, isRTL: lang === 'ar' }),
}));
