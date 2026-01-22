'use client';

import { createContext, useContext, useState, useEffect } from 'react';
import { getCookie, setCookie } from '@/lib/utils';
import { translations, getTranslation } from '@/lib/translations';

const LangContext = createContext(null);

const SUPPORTED_LANGS = ['en', 'ru', 'fr', 'es', 'zh', 'hi'];

export function LangProvider({ children, initialLang = 'en' }) {
  const [lang, setLangState] = useState(initialLang);

  useEffect(() => {
    const savedLang = getCookie('lang');
    if (savedLang && SUPPORTED_LANGS.includes(savedLang)) {
      setLangState(savedLang);
    }
  }, []);

  const setLang = (newLang) => {
    if (SUPPORTED_LANGS.includes(newLang)) {
      setLangState(newLang);
      setCookie('lang', newLang, 365);
    }
  };

  const t = getTranslation(lang);

  return (
    <LangContext.Provider value={{ lang, setLang, t, SUPPORTED_LANGS }}>
      {children}
    </LangContext.Provider>
  );
}

export function useLang() {
  const context = useContext(LangContext);
  if (!context) {
    throw new Error('useLang must be used within LangProvider');
  }
  return context;
}
