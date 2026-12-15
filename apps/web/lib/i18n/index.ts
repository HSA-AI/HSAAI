/**
 * HSAAI Web i18n Configuration (Phase 17)
 * ==========================================
 * Full internationalization: Arabic + English, RTL support, plural rules.
 */
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';

import enCommon from '@/locales/en/common.json';
import arCommon from '@/locales/ar/common.json';

export const SUPPORTED_LANGUAGES = ['ar', 'en'] as const;
export type SupportedLanguage = typeof SUPPORTED_LANGUAGES[number];

export const DEFAULT_LANGUAGE: SupportedLanguage = 'ar';
export const FALLBACK_LANGUAGE: SupportedLanguage = 'en';

export const isRTL = (lang: string): boolean => lang === 'ar';

i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources: {
      en: { common: enCommon },
      ar: { common: arCommon },
    },
    // FIX (UI redesign): no `lng` override — when `lng` is set i18next skips
    // the detector AND the cache still writes the default on init, clobbering
    // the stored user preference on every reload. Detection order below gives:
    // stored preference → SSR html lang (ar, Arabic-first default).
    fallbackLng: FALLBACK_LANGUAGE,
    defaultNS: 'common',
    ns: ['common'],
    interpolation: {
      escapeValue: false,
    },
    react: {
      useSuspense: false,
    },
    detection: {
      order: ['localStorage', 'htmlTag'],
      lookupLocalStorage: 'hsaai-language',
      caches: ['localStorage'],
    },
  });

// HSAAI V5: i18next Formatter API.
const formatter = i18n.services.formatter;

if (!formatter) {
  throw new Error('HSAAI i18n formatter unavailable');
}

const formatDate = (
  value: unknown,
  lang?: string
): string => {
  if (!(value instanceof Date)) {
    return String(value ?? '');
  }

  return new Intl.DateTimeFormat(lang, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(value);
};

formatter.add(
  'date',
  (value: unknown, lang?: string) =>
    formatDate(value, lang)
);

formatter.add(
  'datetime',
  (value: unknown, lang?: string) =>
    formatDate(value, lang)
);

formatter.add(
  'currency',
  (value: unknown, lang?: string) => {
    if (value instanceof Date) {
      return formatDate(value, lang);
    }

    const amount =
      typeof value === 'bigint'
        ? value
        : typeof value === 'number' ||
          typeof value === 'string'
          ? Number(value)
          : NaN;

    return new Intl.NumberFormat(lang, {
      style: 'currency',
      currency: lang === 'ar' ? 'SAR' : 'USD',
    }).format(amount);
  }
);

formatter.add(
  'number',
  (value: unknown, lang?: string) => {
    if (value instanceof Date) {
      return formatDate(value, lang);
    }

    const number =
      typeof value === 'bigint'
        ? value
        : typeof value === 'number' ||
          typeof value === 'string'
          ? Number(value)
          : NaN;

    return new Intl.NumberFormat(lang)
      .format(number);
  }
);

// Apply RTL direction
export const applyDirection = (lang: string) => {
  if (typeof document !== 'undefined') {
    document.documentElement.dir = isRTL(lang) ? 'rtl' : 'ltr';
    document.documentElement.lang = lang;
  }
};

// Apply on language change
i18n.on('languageChanged', applyDirection);

// Initialize direction
applyDirection(i18n.language);

export const changeLanguage = async (lang: SupportedLanguage) => {
  await i18n.changeLanguage(lang);
  applyDirection(lang);
};

export const getCurrentLanguage = (): SupportedLanguage =>
  (i18n.language as SupportedLanguage) || DEFAULT_LANGUAGE;

export default i18n;
