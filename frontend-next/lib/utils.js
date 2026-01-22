import { clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs) {
  return twMerge(clsx(inputs))
}

// API URL
export const API_URL = process.env.NEXT_PUBLIC_API_URL || 'https://predictiq-3.preview.emergentagent.com/api';

// Localized field helper
export function localizedField(lang, ru, en, fr, es, zh, hi) {
  switch (lang) {
    case "ru": return ru || en || "";
    case "fr": return fr || en || "";
    case "es": return es || en || "";
    case "zh": return zh || en || "";
    case "hi": return hi || en || "";
    default: return en || "";
  }
}

// Translations
export const translations = {
  en: {
    home: "Home",
    markets: "Markets",
    news: "News",
    analytics: "Analytics",
    admin: "Admin",
    login: "Login",
    logout: "Logout",
    register: "Register",
    email: "Email",
    password: "Password",
    signIn: "Sign In",
    signUp: "Sign Up",
    trendingMarkets: "Trending markets",
    latestNews: "Latest news",
    latestAnalytics: "Latest analytics",
    allMarkets: "All markets",
    allNews: "All news",
    allAnalytics: "All analytics",
    providersStatus: "Providers status",
    comments: "Comments",
    openOnSite: "Open on provider",
    fetchedAt: "updated",
    polymarket: "Polymarket",
    kalshi: "Kalshi",
    opinion: "Opinion.trade",
    loading: "Loading...",
    noResults: "No results",
    yes: "YES",
    no: "NO",
  },
  ru: {
    home: "Главная",
    markets: "Рынки",
    news: "Новости",
    analytics: "Аналитика",
    admin: "Админ",
    login: "Вход",
    logout: "Выход",
    register: "Регистрация",
    email: "Email",
    password: "Пароль",
    signIn: "Войти",
    signUp: "Зарегистрироваться",
    trendingMarkets: "Популярные рынки",
    latestNews: "Последние новости",
    latestAnalytics: "Последняя аналитика",
    allMarkets: "Все рынки",
    allNews: "Все новости",
    allAnalytics: "Вся аналитика",
    providersStatus: "Статус провайдеров",
    comments: "Комментарии",
    openOnSite: "Открыть на сайте",
    fetchedAt: "обновлено",
    polymarket: "Polymarket",
    kalshi: "Kalshi",
    opinion: "Opinion.trade",
    loading: "Загрузка...",
    noResults: "Нет результатов",
    yes: "ДА",
    no: "НЕТ",
  },
};
