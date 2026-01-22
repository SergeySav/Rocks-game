import { useCallback, useEffect, useMemo, useState } from "react";
import { BrowserRouter, Routes, Route, NavLink, useNavigate, useParams } from "react-router-dom";
import axios from "axios";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import "@/App.css";
import "@/index.css";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Separator } from "@/components/ui/separator";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { toast } from "@/hooks/use-toast";
import { Toaster } from "@/components/ui/toaster";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// ---------------- i18n ----------------
const translations = {
  ru: {
    brand: "Forecast Insight",
    tagline: "Информационно‑аналитическая система на базе рынков предсказаний",
    markets: "Рынки",
    news: "Новости",
    analytics: "Аналитика",
    admin: "Админ",
    login: "Вход",
    register: "Регистрация",
    logout: "Выйти",
    trendingMarkets: "Трендовые рынки",
    latestNews: "Последние новости",
    latestAnalytics: "Свежая аналитика",
    refreshMarkets: "Обновить рынки",
    provider: "Источник",
    search: "Поиск",
    all: "Все",
    polymarket: "Polymarket",
    kalshi: "Kalshi",
    opinion: "Opinion.trade",
    openOnSite: "Открыть на площадке",
    comments: "Комментарии",
    writeComment: "Написать комментарий",
    commentPlaceholder: "Ваш комментарий…",
    send: "Отправить",
    needLoginToComment: "Чтобы комментировать, войдите в аккаунт.",
    email: "Email",
    password: "Пароль",
    displayName: "Имя",
    createAccount: "Создать аккаунт",
    signIn: "Войти",
    createPost: "Создать",
    editPost: "Сохранить",
    deletePost: "Удалить",
    titleRu: "Заголовок (RU)",
    titleEn: "Заголовок (EN)",
    summaryRu: "Кратко (RU)",
    summaryEn: "Summary (EN)",
    bodyRu: "Текст (RU, Markdown)",
    bodyEn: "Body (EN, Markdown)",
    tags: "Теги (через запятую)",
    sourceUrl: "Ссылка на источник (опц.)",
    excerptRu: "Экстракт (RU)",
    excerptEn: "Excerpt (EN)",
    providersStatus: "Статус источников",
    fetchedAt: "обновлено",
    providerKeys: "Ключи провайдеров",
    opinionApiKey: "Opinion API key",
    saveKeys: "Сохранить ключи",
    keysSaved: "Ключи сохранены",
    needsKeyHint: "Для Opinion.trade нужен API key. Добавьте его в Админке.",
    language: "Язык",
  },
  en: {
    brand: "Forecast Insight",
    tagline: "An information & analytics system powered by prediction markets",
    markets: "Markets",
    news: "News",
    analytics: "Analytics",
    admin: "Admin",
    login: "Login",
    register: "Register",
    logout: "Logout",
    trendingMarkets: "Trending markets",
    latestNews: "Latest news",
    latestAnalytics: "Latest analytics",
    refreshMarkets: "Refresh markets",
    provider: "Provider",
    search: "Search",
    all: "All",
    polymarket: "Polymarket",
    kalshi: "Kalshi",
    opinion: "Opinion.trade",
    openOnSite: "Open on provider",
    comments: "Comments",
    writeComment: "Write a comment",
    commentPlaceholder: "Your comment…",
    send: "Send",
    needLoginToComment: "Please login to comment.",
    email: "Email",
    password: "Password",
    displayName: "Name",
    createAccount: "Create account",
    signIn: "Sign in",
    createPost: "Create",
    editPost: "Save",
    deletePost: "Delete",
    titleRu: "Title (RU)",
    titleEn: "Title (EN)",
    summaryRu: "Summary (RU)",
    summaryEn: "Summary (EN)",
    bodyRu: "Body (RU, Markdown)",
    bodyEn: "Body (EN, Markdown)",
    tags: "Tags (comma-separated)",
    sourceUrl: "Source URL (optional)",
    excerptRu: "Excerpt (RU)",
    excerptEn: "Excerpt (EN)",
    providersStatus: "Providers status",
    fetchedAt: "updated",
    providerKeys: "Provider keys",
    opinionApiKey: "Opinion API key",
    saveKeys: "Save keys",
    keysSaved: "Keys saved",
    needsKeyHint: "Opinion.trade requires an API key. Add it in Admin.",
    language: "Language",
  },
  fr: {
    brand: "Forecast Insight",
    tagline: "Système d’information et d’analyse basé sur les marchés de prédiction",
    markets: "Marchés",
    news: "Actualités",
    analytics: "Analyses",
    admin: "Admin",
    login: "Connexion",
    register: "Inscription",
    logout: "Déconnexion",
    trendingMarkets: "Marchés tendance",
    latestNews: "Dernières actualités",
    latestAnalytics: "Analyses récentes",
    refreshMarkets: "Actualiser les marchés",
    provider: "Plateforme",
    search: "Recherche",
    all: "Tout",
    polymarket: "Polymarket",
    kalshi: "Kalshi",
    opinion: "Opinion.trade",
    openOnSite: "Ouvrir sur la plateforme",
    comments: "Commentaires",
    writeComment: "Écrire un commentaire",
    commentPlaceholder: "Votre commentaire…",
    send: "Envoyer",
    needLoginToComment: "Connectez-vous pour commenter.",
    email: "Email",
    password: "Mot de passe",
    displayName: "Nom",
    createAccount: "Créer un compte",
    signIn: "Se connecter",
    createPost: "Créer",
    editPost: "Enregistrer",
    deletePost: "Supprimer",
    titleRu: "Titre (RU)",
    titleEn: "Titre (EN)",
    summaryRu: "Résumé (RU)",
    summaryEn: "Résumé (EN)",
    bodyRu: "Texte (RU, Markdown)",
    bodyEn: "Texte (EN, Markdown)",
    tags: "Tags (séparés par des virgules)",
    sourceUrl: "URL source (optionnel)",
    excerptRu: "Extrait (RU)",
    excerptEn: "Extrait (EN)",
    providersStatus: "Statut des sources",
    fetchedAt: "mis à jour",
    providerKeys: "Clés des fournisseurs",
    opinionApiKey: "Clé API Opinion",
    saveKeys: "Enregistrer les clés",
    keysSaved: "Clés enregistrées",
    needsKeyHint: "Opinion.trade nécessite une clé API. Ajoutez-la dans Admin.",
    language: "Langue",
  },
  es: {
    brand: "Forecast Insight",
    tagline: "Sistema de información y análisis basado en mercados de predicción",
    markets: "Mercados",
    news: "Noticias",
    analytics: "Análisis",
    admin: "Admin",
    login: "Iniciar sesión",
    register: "Registrarse",
    logout: "Cerrar sesión",
    trendingMarkets: "Mercados en tendencia",
    latestNews: "Últimas noticias",
    latestAnalytics: "Análisis recientes",
    refreshMarkets: "Actualizar mercados",
    provider: "Proveedor",
    search: "Buscar",
    all: "Todos",
    polymarket: "Polymarket",
    kalshi: "Kalshi",
    opinion: "Opinion.trade",
    openOnSite: "Abrir en el proveedor",
    comments: "Comentarios",
    writeComment: "Escribir un comentario",
    commentPlaceholder: "Tu comentario…",
    send: "Enviar",
    needLoginToComment: "Inicia sesión para comentar.",
    email: "Email",
    password: "Contraseña",
    displayName: "Nombre",
    createAccount: "Crear cuenta",
    signIn: "Entrar",
    createPost: "Crear",
    editPost: "Guardar",
    deletePost: "Eliminar",
    titleRu: "Título (RU)",
    titleEn: "Título (EN)",
    summaryRu: "Resumen (RU)",
    summaryEn: "Resumen (EN)",
    bodyRu: "Texto (RU, Markdown)",
    bodyEn: "Texto (EN, Markdown)",
    tags: "Etiquetas (separadas por comas)",
    sourceUrl: "URL de fuente (opcional)",
    excerptRu: "Extracto (RU)",
    excerptEn: "Extracto (EN)",
    providersStatus: "Estado de proveedores",
    fetchedAt: "actualizado",
    providerKeys: "Claves de proveedor",
    opinionApiKey: "API key de Opinion",
    saveKeys: "Guardar claves",
    keysSaved: "Claves guardadas",
    needsKeyHint: "Opinion.trade requiere una API key. Añádela en Admin.",
    language: "Idioma",
  },
  zh: {
    brand: "Forecast Insight",
    tagline: "基于预测市场的信息与分析系统",
    markets: "市场",
    news: "新闻",
    analytics: "分析",
    admin: "管理",
    login: "登录",
    register: "注册",
    logout: "退出",
    trendingMarkets: "热门市场",
    latestNews: "最新新闻",
    latestAnalytics: "最新分析",
    refreshMarkets: "刷新市场",
    provider: "来源",
    search: "搜索",
    all: "全部",
    polymarket: "Polymarket",
    kalshi: "Kalshi",
    opinion: "Opinion.trade",
    openOnSite: "在平台打开",
    comments: "评论",
    writeComment: "写评论",
    commentPlaceholder: "你的评论…",
    send: "发送",
    needLoginToComment: "请先登录再评论。",
    email: "邮箱",
    password: "密码",
    displayName: "昵称",
    createAccount: "创建账号",
    signIn: "登录",
    createPost: "创建",
    editPost: "保存",
    deletePost: "删除",
    titleRu: "标题 (RU)",
    titleEn: "标题 (EN)",
    summaryRu: "摘要 (RU)",
    summaryEn: "摘要 (EN)",
    bodyRu: "正文 (RU, Markdown)",
    bodyEn: "正文 (EN, Markdown)",
    tags: "标签（逗号分隔）",
    sourceUrl: "来源链接（可选）",
    excerptRu: "摘要 (RU)",
    excerptEn: "摘要 (EN)",
    providersStatus: "数据源状态",
    fetchedAt: "更新时间",
    providerKeys: "数据源密钥",
    opinionApiKey: "Opinion API 密钥",
    saveKeys: "保存密钥",
    keysSaved: "密钥已保存",
    needsKeyHint: "Opinion.trade 需要 API 密钥，请在管理页添加。",
    language: "语言",
  },
  hi: {
    brand: "Forecast Insight",
    tagline: "भविष्यवाणी बाजारों पर आधारित सूचना और विश्लेषण प्रणाली",
    markets: "बाज़ार",
    news: "समाचार",
    analytics: "विश्लेषण",
    admin: "एडमिन",
    login: "लॉगिन",
    register: "पंजीकरण",
    logout: "लॉगआउट",
    trendingMarkets: "ट्रेंडिंग बाज़ार",
    latestNews: "नवीनतम समाचार",
    latestAnalytics: "नवीनतम विश्लेषण",
    refreshMarkets: "बाज़ार रीफ्रेश करें",
    provider: "स्रोत",
    search: "खोज",
    all: "सभी",
    polymarket: "Polymarket",
    kalshi: "Kalshi",
    opinion: "Opinion.trade",
    openOnSite: "प्लेटफॉर्म पर खोलें",
    comments: "टिप्पणियां",
    writeComment: "टिप्पणी लिखें",
    commentPlaceholder: "आपकी टिप्पणी…",
    send: "भेजें",
    needLoginToComment: "टिप्पणी करने के लिए लॉगिन करें।",
    email: "ईमेल",
    password: "पासवर्ड",
    displayName: "नाम",
    createAccount: "खाता बनाएं",
    signIn: "साइन इन",
    createPost: "बनाएं",
    editPost: "सहेजें",
    deletePost: "हटाएं",
    titleRu: "शीर्षक (RU)",
    titleEn: "शीर्षक (EN)",
    summaryRu: "सारांश (RU)",
    summaryEn: "सारांश (EN)",
    bodyRu: "मुख्य भाग (RU)",
    bodyEn: "मुख्य भाग (EN)",
    tags: "टैग (अल्पविराम से अलग)",
    sourceUrl: "स्रोत URL (वैकल्पिक)",
    excerptRu: "अंश (RU)",
    excerptEn: "अंश (EN)",
    providersStatus: "स्रोत स्थिति",
    fetchedAt: "अपडेट",
    providerKeys: "प्रदाता कुंजियां",
    opinionApiKey: "Opinion API कुंजी",
    saveKeys: "कुंजियां सहेजें",
    keysSaved: "कुंजियां सहेजी गईं",
    needsKeyHint: "Opinion.trade के लिए API कुंजी चाहिए। एडमिन में जोड़ें।",
    language: "भाषा",
  },
};

// Alphabetical by label
const LANG_OPTIONS = [
  { code: "en", label: "EN" },
  { code: "es", label: "ES" },
  { code: "fr", label: "FR" },
  { code: "hi", label: "हिंदी" },
  { code: "ru", label: "RU" },
  { code: "zh", label: "中文" },
];

function useLang() {
  // Always default to EN on each visit (user requirement)
  const [lang, setLang] = useState("en");
  const t = translations[lang] || translations.en;
  return { lang, setLang, t };
}

function useAuth() {
  const [token, setToken] = useState(() => localStorage.getItem("fi_token") || "");
  const [me, setMe] = useState(null);

  const authAxios = useMemo(() => {
    const instance = axios.create();
    instance.interceptors.request.use((config) => {
      if (token) config.headers.Authorization = `Bearer ${token}`;
      return config;
    });
    return instance;
  }, [token]);

  const refreshMe = useCallback(async () => {
    if (!token) {
      setMe(null);
      return;
    }
    try {
      const res = await authAxios.get(`${API}/auth/me`);
      setMe(res.data);
    } catch {
      setMe(null);
    }
  }, [token, authAxios]);

  useEffect(() => {
    // Avoid triggering React hook lint rule about sync setState in effects
    const tid = setTimeout(() => {
      refreshMe();
    }, 0);
    return () => clearTimeout(tid);
  }, [refreshMe]);

  const login = async (email, password) => {
    const res = await axios.post(`${API}/auth/login`, { email, password });
    localStorage.setItem("fi_token", res.data.access_token);
    setToken(res.data.access_token);
  };

  const logout = () => {
    localStorage.removeItem("fi_token");
    setToken("");
    setMe(null);
  };

  const register = async (email, password, displayName) => {
    await axios.post(`${API}/auth/register`, { email, password, display_name: displayName });
    await login(email, password);
  };

  return { token, me, login, register, logout, authAxios, refreshMe };
}

function localizedField(lang, ruValue, enValue, frValue, esValue, zhValue, hiValue) {
  if (lang === "ru") return ruValue || enValue;
  if (lang === "fr") return frValue || enValue;
  if (lang === "es") return esValue || enValue;
  if (lang === "zh") return zhValue || enValue;
  if (lang === "hi") return hiValue || enValue;
  return enValue;
}

function Shell({ children, langState, auth }) {
  const { lang, setLang, t } = langState;

  return (
    <div
      data-testid="app-shell"
      className="min-h-screen bg-[radial-gradient(80%_60%_at_20%_10%,rgba(120,119,198,0.18),transparent_60%),radial-gradient(60%_50%_at_90%_20%,rgba(34,211,238,0.12),transparent_55%),linear-gradient(180deg,hsl(var(--background))_0%,hsl(var(--background))_100%)]"
    >
      <header className="sticky top-0 z-40 border-b bg-background/70 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-zinc-900 via-zinc-800 to-zinc-700 ring-1 ring-zinc-200/20 dark:ring-zinc-800/60" />
            <div>
              <div data-testid="brand-title" className="text-sm font-semibold tracking-wide text-foreground">
                {t.brand}
              </div>
              <div data-testid="brand-tagline" className="text-xs text-muted-foreground">
                {t.tagline}
              </div>
            </div>
          </div>

          <nav className="hidden items-center gap-1 md:flex">
            <TopLink to="/" label={t.brand} testid="nav-home-link" end />
            <TopLink to="/markets" label={t.markets} testid="nav-markets-link" />
            <TopLink to="/news" label={t.news} testid="nav-news-link" />
            <TopLink to="/analytics" label={t.analytics} testid="nav-analytics-link" />
            {auth.me?.is_admin ? <TopLink to="/admin" label={t.admin} testid="nav-admin-link" /> : null}
          </nav>

          <div className="flex items-center gap-2">
            <Select value={lang} onValueChange={setLang}>
              <SelectTrigger data-testid="language-select-trigger" className="h-9 w-[80px] rounded-full">
                <SelectValue data-testid="language-select-value" />
              </SelectTrigger>
              <SelectContent>
                {LANG_OPTIONS.map((opt) => (
                  <SelectItem key={opt.code} value={opt.code} data-testid={`language-select-item-${opt.code}`}>
                    {opt.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            {auth.me ? (
              <div className="flex items-center gap-2">
                <div data-testid="current-user-chip" className="hidden rounded-full border px-3 py-1 text-xs text-muted-foreground md:block">
                  {auth.me.display_name}
                </div>
                <Button data-testid="logout-button" variant="default" className="h-9 rounded-full" onClick={auth.logout}>
                  {t.logout}
                </Button>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <NavLink
                  data-testid="login-link"
                  to="/login"
                  className={({ isActive }) =>
                    `rounded-full px-3 py-2 text-sm ${isActive ? "bg-muted" : "hover:bg-muted"}`
                  }
                >
                  {t.login}
                </NavLink>
                <Button data-testid="register-link" asChild className="h-9 rounded-full">
                  <NavLink to="/register">{t.register}</NavLink>
                </Button>
              </div>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>

      <footer className="border-t bg-background/40">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-6 text-xs text-muted-foreground md:flex-row md:items-center md:justify-between">
          <div data-testid="footer-left">© {new Date().getFullYear()} Forecast Insight</div>
          <div data-testid="footer-right">Polymarket • Kalshi • Opinion.trade • Manifold • Futuur</div>
        </div>
      </footer>

      <Toaster />
    </div>
  );
}

function TopLink({ to, label, testid, end }) {
  return (
    <NavLink
      data-testid={testid}
      to={to}
      end={end}
      className={({ isActive }) =>
        `rounded-full px-3 py-2 text-sm transition-colors ${
          isActive ? "bg-muted text-foreground" : "text-muted-foreground hover:bg-muted hover:text-foreground"
        }`
      }
    >
      {label}
    </NavLink>
  );
}

// ---------------- Pages ----------------

function HomePage({ langState }) {
  const { t, lang } = langState;
  const [markets, setMarkets] = useState([]);
  const [news, setNews] = useState([]);
  const [articles, setArticles] = useState([]);
  const [providers, setProviders] = useState(null);

  useEffect(() => {
    const load = async () => {
      try {
        const [m, n, a, p] = await Promise.all([
          axios.get(`${API}/home/featured-markets?limit=4&lang=${lang}`),
          axios.get(`${API}/news?limit=4&offset=0`),
          axios.get(`${API}/articles?limit=6&offset=0`),
          axios.get(`${API}/providers/status`),
        ]);
        setMarkets(m.data || []);
        setNews(n.data || []);
        setArticles(a.data || []);
        setProviders(p.data);
      } catch (e) {
        toast({ title: "API error", description: String(e?.message || e) });
      }
    };
    load();
  }, [lang]);

  const heroSubtitle = {
    ru: "Агрегатор рынков предсказаний. Аналитика, рынки и новости — из Polymarket, Kalshi, Opinion.trade, Manifold и Futuur.",
    fr: "Agrégateur de marchés de prédiction. Analyses, marchés et actualités — Polymarket, Kalshi, Opinion.trade, Manifold et Futuur.",
    es: "Agregador de mercados de predicción. Análisis, mercados y noticias — Polymarket, Kalshi, Opinion.trade, Manifold y Futuur.",
    zh: "预测市场聚合器。分析、市场和新闻 — 来自 Polymarket、Kalshi、Opinion.trade、Manifold 和 Futuur。",
    hi: "भविष्यवाणी बाजार एग्रीगेटर। विश्लेषण, बाजार और समाचार — Polymarket, Kalshi, Opinion.trade, Manifold और Futuur से।",
    en: "Prediction markets aggregator. Analytics, markets and news — from Polymarket, Kalshi, Opinion.trade, Manifold & Futuur."
  };

  return (
    <div data-testid="home-page" className="space-y-10">
      {/* Hero Section - Name & Purpose */}
      <section className="text-center py-8">
        <h1 data-testid="home-title" className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight">
          {t.brand}
        </h1>
        <p data-testid="home-subtitle" className="mt-4 text-lg md:text-xl text-muted-foreground max-w-3xl mx-auto">
          {heroSubtitle[lang] || heroSubtitle.en}
        </p>
      </section>

      {/* Analytics - Central Block */}
      <section>
        <div className="flex items-end justify-between mb-4">
          <h2 data-testid="home-latest-analytics-title" className="text-2xl font-semibold">
            {t.latestAnalytics}
          </h2>
          <NavLink data-testid="home-analytics-more-link" to="/analytics" className="text-sm text-muted-foreground hover:text-foreground">
            {lang === "ru" ? "Вся аналитика →" : lang === "fr" ? "Toutes les analyses →" : lang === "es" ? "Todos los análisis →" : lang === "zh" ? "全部分析 →" : lang === "hi" ? "सभी विश्लेषण →" : "All analytics →"}
          </NavLink>
        </div>
        <div data-testid="home-analytics-grid" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {articles.slice(0, 6).map((a) => (
            <Card key={a.id} className="rounded-2xl bg-card/70 hover:shadow-md transition-shadow">
              <NavLink to={`/analytics/${a.id}`} className="block p-4">
                <h3 data-testid={`home-article-${a.id}-title`} className="font-medium text-base line-clamp-2 mb-2">
                  {localizedField(lang, a.title_ru, a.title_en, a.title_fr, a.title_es, a.title_zh, a.title_hi)}
                </h3>
                <p data-testid={`home-article-${a.id}-excerpt`} className="text-sm text-muted-foreground line-clamp-2">
                  {localizedField(lang, a.excerpt_ru, a.excerpt_en, a.excerpt_fr, a.excerpt_es, a.excerpt_zh, a.excerpt_hi)}
                </p>
              </NavLink>
            </Card>
          ))}
        </div>
      </section>

      {/* Trending Markets */}
      <section>
        <div className="flex items-end justify-between mb-4">
          <h2 data-testid="home-trending-markets-title" className="text-2xl font-semibold">
            {t.trendingMarkets}
          </h2>
          <NavLink data-testid="home-markets-more-link" to="/markets" className="text-sm text-muted-foreground hover:text-foreground">
            {lang === "ru" ? "Все рынки →" : lang === "fr" ? "Tous les marchés →" : lang === "es" ? "Todos los mercados →" : lang === "zh" ? "全部市场 →" : lang === "hi" ? "सभी बाज़ार →" : "All markets →"}
          </NavLink>
        </div>
        <div data-testid="home-markets-grid" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {markets.map((m) => (
            <MarketCard key={m.id} market={m} langState={langState} />
          ))}
        </div>
      </section>

      {/* Latest News */}
      <section>
        <div className="flex items-end justify-between mb-4">
          <h2 data-testid="home-latest-news-title" className="text-2xl font-semibold">
            {t.latestNews}
          </h2>
          <NavLink data-testid="home-news-more-link" to="/news" className="text-sm text-muted-foreground hover:text-foreground">
            {lang === "ru" ? "Все новости →" : lang === "fr" ? "Toutes les actualités →" : lang === "es" ? "Todas las noticias →" : lang === "zh" ? "全部新闻 →" : lang === "hi" ? "सभी समाचार →" : "All news →"}
          </NavLink>
        </div>
        <div data-testid="home-news-grid" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {news.map((n) => (
            <Card key={n.id} className="rounded-2xl bg-card/70 hover:shadow-md transition-shadow">
              <NavLink to={`/news/${n.id}`} className="block p-4">
                <h3 data-testid={`home-news-${n.id}-title`} className="font-medium text-base line-clamp-2 mb-2">
                  {localizedField(lang, n.title_ru, n.title_en, n.title_fr, n.title_es, n.title_zh, n.title_hi)}
                </h3>
                <p data-testid={`home-news-${n.id}-summary`} className="text-sm text-muted-foreground line-clamp-2">
                  {localizedField(lang, n.summary_ru, n.summary_en, n.summary_fr, n.summary_es, n.summary_zh, n.summary_hi)}
                </p>
              </NavLink>
            </Card>
          ))}
        </div>
      </section>

      {/* Providers Status Dashboard - Compact */}
      <section>
        <h2 data-testid="providers-status-title" className="text-lg font-medium mb-3 text-muted-foreground">
          {t.providersStatus}
        </h2>
        <div data-testid="providers-status-grid" className="flex flex-wrap gap-2">
          {providers ? (
            <>
              <StatusBadge name={t.polymarket} value={providers.polymarket} testid="provider-status-polymarket" />
              <StatusBadge name={t.kalshi} value={providers.kalshi} testid="provider-status-kalshi" />
              <StatusBadge name={t.opinion} value={providers.opinion} testid="provider-status-opinion" />
              <StatusBadge name="Manifold" value={providers.manifold} testid="provider-status-manifold" />
              <StatusBadge name="Futuur" value={providers.futuur} testid="provider-status-futuur" />
            </>
          ) : (
            <div data-testid="providers-status-loading" className="text-xs text-muted-foreground">
              Loading…
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

function StatusBadge({ name, value, testid }) {
  const status = typeof value === "object" ? value.status : value;
  const count = typeof value === "object" ? value.count : null;
  
  return (
    <div data-testid={testid} className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium ${status === "ok" ? "bg-green-100 text-green-700" : status === "needs_token" ? "bg-yellow-100 text-yellow-700" : "bg-gray-100 text-gray-600"}`}>
      <span>{name}</span>
      <span className="font-bold">{count ?? 0}</span>
    </div>
  );
}

function StatusCard({ name, value, testid }) {
  const status = typeof value === "object" ? value.status : value;
  const count = typeof value === "object" ? value.count : null;
  
  return (
    <Card data-testid={testid} className="rounded-xl bg-card/70 p-4">
      <div className="text-sm font-medium">{name}</div>
      <div className="flex items-center justify-between mt-2">
        <span className="text-2xl font-bold">{count ?? 0}</span>
        <span className={`text-xs px-2 py-1 rounded-full ${status === "ok" ? "bg-green-100 text-green-700" : status === "needs_token" ? "bg-yellow-100 text-yellow-700" : "bg-gray-100 text-gray-600"}`}>
          {status}
        </span>
      </div>
    </Card>
  );
}

function StatusRow({ name, value, testid }) {
  // value is now an object: { status: string, count: number }
  const status = typeof value === "object" ? value.status : value;
  const count = typeof value === "object" ? value.count : null;
  
  return (
    <div data-testid={testid} className="flex items-center justify-between rounded-xl border bg-background/60 px-3 py-2">
      <div className="text-muted-foreground">{name}</div>
      <div className="flex items-center gap-2">
        {count !== null && (
          <span className="text-xs text-muted-foreground">{count} markets</span>
        )}
        <span className={`font-mono text-xs ${status === "ok" ? "text-green-600" : status === "needs_token" ? "text-yellow-600" : "text-muted-foreground"}`}>
          {status}
        </span>
      </div>
    </div>
  );
}

function MarketCard({ market, langState }) {
  const { t } = langState;
  const providerLabel =
    market.provider === "polymarket"
      ? t.polymarket
      : market.provider === "kalshi"
        ? t.kalshi
        : market.provider === "opinion"
          ? t.opinion
          : market.provider === "manifold"
            ? "Manifold"
            : market.provider === "futuur"
              ? "Futuur"
              : market.provider;

  return (
    <NavLink
      data-testid={`market-card-link-${market.id}`}
      to={`/markets/${market.id}`}
      className="group block rounded-2xl border bg-card/70 p-4 shadow-sm transition-colors hover:bg-card"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <div data-testid={`market-card-provider-${market.id}`} className="text-xs text-muted-foreground">
            {providerLabel}
          </div>
          <div data-testid={`market-card-title-${market.id}`} className="mt-1 line-clamp-2 text-sm font-semibold">
            {market.title}
          </div>
        </div>
        <div className="rounded-full bg-muted px-2 py-1 text-xs text-muted-foreground">
          {market.yes_price != null ? `YES ${Math.round(market.yes_price * 100)}%` : "—"}
        </div>
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        <Badge data-testid={`market-card-status-${market.id}`} variant="secondary" className="rounded-full">
          {market.status}
        </Badge>
        <Badge data-testid={`market-card-updated-${market.id}`} variant="outline" className="rounded-full">
          {t.fetchedAt}: {new Date(market.fetched_at).toLocaleString()}
        </Badge>
      </div>
    </NavLink>
  );
}

function SmallPostCard({ href, title, subtitle, meta, testidPrefix }) {
  return (
    <NavLink
      data-testid={`${testidPrefix}-link`}
      to={href}
      className="block rounded-2xl border bg-card/70 p-4 shadow-sm transition-colors hover:bg-card"
    >
      <div className="flex items-start justify-between gap-3">
        <div data-testid={`${testidPrefix}-title`} className="text-sm font-semibold">
          {title}
        </div>
        {meta ? (
          <Badge data-testid={`${testidPrefix}-meta`} variant="secondary" className="rounded-full whitespace-nowrap">
            source
          </Badge>
        ) : null}
      </div>
      <div data-testid={`${testidPrefix}-subtitle`} className="mt-1 line-clamp-2 text-sm text-muted-foreground">
        {subtitle}
      </div>
      {meta ? (
        <div data-testid={`${testidPrefix}-source`} className="mt-2 line-clamp-1 text-xs text-muted-foreground">
          {meta}
        </div>
      ) : null}
    </NavLink>
  );
}

function ProviderColumn({ title, items, testidPrefix, langState, className }) {
  return (
    <div data-testid={testidPrefix} className={`space-y-3 ${className || ""}`.trim()}>
      <div className="flex items-center justify-between">
        <h2 data-testid={`${testidPrefix}-title`} className="text-base font-semibold text-foreground">
          {title}
        </h2>
        <Badge data-testid={`${testidPrefix}-count`} variant="secondary" className="rounded-full">
          {items.length}
        </Badge>
      </div>
      <div data-testid={`${testidPrefix}-list`} className="grid gap-3">
        {items.length === 0 ? (
          <div
            data-testid={`${testidPrefix}-empty`}
            className="rounded-2xl border bg-card/70 p-4 text-sm text-muted-foreground"
          >
            —
          </div>
        ) : (
          items.map((m) => <MarketCard key={m.id} market={m} langState={langState} />)
        )}
      </div>
    </div>
  );
}

function MarketsPage({ langState }) {
  const { t } = langState;
  const [provider, setProvider] = useState("all");
  const [q, setQ] = useState("");
  const [lists, setLists] = useState({
    polymarket: [],
    kalshi: [],
    opinion: [],
    manifold: [],
    futuur: [],
  });
  const [loading, setLoading] = useState(true);

  const fetchProvider = async (p, nextQ, currentLang) => {
    const params = new URLSearchParams();
    params.set("limit", "60");
    params.set("offset", "0");
    params.set("provider", p);
    params.set("lang", currentLang);
    if (nextQ.trim()) params.set("q", nextQ.trim());
    const res = await axios.get(`${API}/markets?${params.toString()}`);
    return res.data || [];
  };

  const load = useCallback(
    async (nextProvider = provider, nextQ = q) => {
      setLoading(true);
      try {
        if (nextProvider === "all") {
          // Fetch each provider so "All" really shows all markets (grouped)
          const [pm, ka, op, ma, fu] = await Promise.all([
            fetchProvider("polymarket", nextQ, langState.lang),
            fetchProvider("kalshi", nextQ, langState.lang),
            fetchProvider("opinion", nextQ, langState.lang),
            fetchProvider("manifold", nextQ, langState.lang),
            fetchProvider("futuur", nextQ, langState.lang),
          ]);
          setLists({ polymarket: pm, kalshi: ka, opinion: op, manifold: ma, futuur: fu });
        } else {
          const one = await fetchProvider(nextProvider, nextQ, langState.lang);
          setLists({ polymarket: [], kalshi: [], opinion: [], manifold: [], futuur: [], [nextProvider]: one });
        }
      } catch (e) {
        toast({ title: "API error", description: String(e?.message || e) });
      } finally {
        setLoading(false);
      }
    },
    [provider, q, langState.lang]
  );

  useEffect(() => {
    load(provider, q);
  }, [provider, q, load]);

  return (
    <div data-testid="markets-page" className="space-y-5">
      <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <h1 data-testid="markets-title" className="text-3xl font-semibold tracking-tight">
            {t.markets}
          </h1>
          <p data-testid="markets-subtitle" className="mt-1 text-sm text-muted-foreground">
            {t.provider} • {t.search}
          </p>
        </div>

        <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
          <div className="flex flex-wrap items-center gap-2">
            <Button
              data-testid="provider-all-button"
              variant={provider === "all" ? "default" : "secondary"}
              className="h-9 rounded-full"
              onClick={() => {
                setProvider("all");
                load("all", q);
              }}
            >
              {t.all}
            </Button>
            <Button
              data-testid="provider-polymarket-button"
              variant={provider === "polymarket" ? "default" : "secondary"}
              className="h-9 rounded-full"
              onClick={() => {
                setProvider("polymarket");
                load("polymarket", q);
              }}
            >
              {t.polymarket}
            </Button>
            <Button
              data-testid="provider-kalshi-button"
              variant={provider === "kalshi" ? "default" : "secondary"}
              className="h-9 rounded-full"
              onClick={() => {
                setProvider("kalshi");
                load("kalshi", q);
              }}
            >
              {t.kalshi}
            </Button>
            <Button
              data-testid="provider-opinion-button"
              variant={provider === "opinion" ? "default" : "secondary"}
              className="h-9 rounded-full"
              onClick={() => {
                setProvider("opinion");
                load("opinion", q);
              }}
            >
              {t.opinion}
            </Button>
            <Button
              data-testid="provider-manifold-button"
              variant={provider === "manifold" ? "default" : "secondary"}
              className="h-9 rounded-full"
              onClick={() => {
                setProvider("manifold");
                load("manifold", q);
              }}
            >
              Manifold
            </Button>
            <Button
              data-testid="provider-futuur-button"
              variant={provider === "futuur" ? "default" : "secondary"}
              className="h-9 rounded-full"
              onClick={() => {
                setProvider("futuur");
                load("futuur", q);
              }}
            >
              Futuur
            </Button>
          </div>

          <div className="flex gap-2">
            <Input
              data-testid="markets-search-input"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder={t.search}
              className="h-9 w-full rounded-full sm:w-64"
            />
            <Button
              data-testid="markets-search-button"
              className="h-9 rounded-full"
              onClick={() => load(provider, q)}
            >
              {t.search}
            </Button>
          </div>
        </div>
      </div>

      {loading ? (
        <div data-testid="markets-loading" className="text-sm text-muted-foreground">
          Loading…
        </div>
      ) : (
        (() => {
          const polymarketItems = lists.polymarket || [];
          const kalshiItems = lists.kalshi || [];
          const opinionItems = lists.opinion || [];
          const manifoldItems = lists.manifold || [];
          const futuurItems = lists.futuur || [];
          
          // When a specific provider is selected, show flat grid
          if (provider !== "all") {
            // Single provider selected - show flat grid without column header
            const items = lists[provider] || [];
            return (
              <div data-testid="markets-grid" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {items.length === 0 ? (
                  <div data-testid="markets-empty" className="col-span-4 rounded-2xl border bg-card/70 p-6 text-sm text-muted-foreground">
                    {langState.lang === "ru"
                      ? "Нет рынков для этого провайдера."
                      : "No markets for this provider."}
                  </div>
                ) : (
                  items.map((m) => <MarketCard key={m.id} market={m} langState={langState} />)
                )}
              </div>
            );
          }

          // "All" selected - interleave markets from ALL providers
          const allLists = [polymarketItems, kalshiItems, opinionItems, manifoldItems, futuurItems];
          const maxLen = Math.max(...allLists.map(l => l.length));
          const interleavedAll = [];
          
          for (let i = 0; i < maxLen; i++) {
            if (polymarketItems[i]) interleavedAll.push(polymarketItems[i]);
            if (kalshiItems[i]) interleavedAll.push(kalshiItems[i]);
            if (opinionItems[i]) interleavedAll.push(opinionItems[i]);
            if (manifoldItems[i]) interleavedAll.push(manifoldItems[i]);
            if (futuurItems[i]) interleavedAll.push(futuurItems[i]);
          }

          return (
            <div data-testid="markets-grid" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {interleavedAll.length === 0 ? (
                <div data-testid="markets-empty" className="col-span-4 rounded-2xl border bg-card/70 p-6 text-sm text-muted-foreground">
                  {langState.lang === "ru"
                    ? "Нет рынков в кеше. Зайдите в Админ и нажмите «Обновить рынки»."
                    : "No markets in cache yet. Go to Admin and click “Refresh markets.”"}
                </div>
              ) : (
                interleavedAll.map((m) => <MarketCard key={m.id} market={m} langState={langState} />)
              )}
            </div>
          );
        })()
      )}
    </div>
  );
}

function MarketDetailPage({ langState, auth }) {
  const { t } = langState;
  const { id } = useParams();
  const [market, setMarket] = useState(null);
  const [comments, setComments] = useState([]);
  const [commentText, setCommentText] = useState("");

  const load = async () => {
    try {
      const [m, c] = await Promise.all([
        axios.get(`${API}/markets/${id}?lang=${langState.lang}`),
        axios.get(`${API}/comments?entity_type=market&entity_id=${encodeURIComponent(id)}`),
      ]);
      setMarket(m.data);
      setComments(c.data || []);
    } catch (e) {
      toast({ title: "API error", description: String(e?.message || e) });
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, langState.lang]);

  const submitComment = async () => {
    if (!auth.token) {
      toast({ title: t.needLoginToComment });
      return;
    }
    try {
      await auth.authAxios.post(`${API}/comments`, { entity_type: "market", entity_id: id, text: commentText });
      setCommentText("");
      await load();
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    }
  };

  if (!market) {
    return (
      <div data-testid="market-detail-loading" className="text-sm text-muted-foreground">
        Loading…
      </div>
    );
  }

  // Get localized title
  const localizedTitle = localizedField(
    langState.lang,
    market.title_ru,
    market.title_en || market.title,
    market.title_fr,
    market.title_es,
    market.title_zh,
    market.title_hi
  );

  return (
    <div data-testid="market-detail-page" className="space-y-6">
      <Card className="rounded-2xl bg-card/70">
        <CardHeader>
          <CardTitle data-testid="market-detail-title">{localizedTitle}</CardTitle>
          <CardDescription data-testid="market-detail-provider">{market.provider}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <Badge data-testid="market-detail-status" variant="secondary" className="rounded-full">
              {market.status}
            </Badge>
            {market.yes_price != null ? (
              <Badge data-testid="market-detail-yes" variant="outline" className="rounded-full">
                YES {Math.round(market.yes_price * 100)}%
              </Badge>
            ) : null}
            {market.no_price != null ? (
              <Badge data-testid="market-detail-no" variant="outline" className="rounded-full">
                NO {Math.round(market.no_price * 100)}%
              </Badge>
            ) : null}
          </div>

          <Button data-testid="market-open-on-provider-button" asChild className="h-10 rounded-full">
            <a href={market.url} target="_blank" rel="noreferrer">
              {t.openOnSite}
            </a>
          </Button>
        </CardContent>
      </Card>

      <CommentsBlock
        langState={langState}
        auth={auth}
        comments={comments}
        commentText={commentText}
        setCommentText={setCommentText}
        onSubmit={submitComment}
        entityTestIdPrefix="market"
      />
    </div>
  );
}

function NewsListPage({ langState }) {
  const { t, lang } = langState;
  const [items, setItems] = useState([]);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await axios.get(`${API}/news?limit=60&offset=0`);
        setItems(res.data || []);
      } catch (e) {
        toast({ title: "API error", description: String(e?.message || e) });
      }
    };
    load();
  }, []);

  return (
    <div data-testid="news-page" className="space-y-5">
      <h1 data-testid="news-title" className="text-3xl font-semibold tracking-tight">
        {t.news}
      </h1>
      <div data-testid="news-grid" className="grid gap-3 sm:grid-cols-2">
        {items.map((n) => (
          <SmallPostCard
            key={n.id}
            href={`/news/${n.id}`}
            title={localizedField(lang, n.title_ru, n.title_en, n.title_fr, n.title_es, n.title_zh)}
            subtitle={localizedField(lang, n.summary_ru, n.summary_en, n.summary_fr, n.summary_es, n.summary_zh)}
            meta={n.source_url}
            testidPrefix={`news-${n.id}`}
          />
        ))}
      </div>
    </div>
  );
}

function NewsDetailPage({ langState, auth }) {
  const { id } = useParams();
  const { lang, t } = langState;
  const [item, setItem] = useState(null);
  const [comments, setComments] = useState([]);
  const [commentText, setCommentText] = useState("");

  const load = async () => {
    try {
      const [n, c] = await Promise.all([
        axios.get(`${API}/news/${id}`),
        axios.get(`${API}/comments?entity_type=news&entity_id=${encodeURIComponent(id)}`),
      ]);
      setItem(n.data);
      setComments(c.data || []);
    } catch (e) {
      toast({ title: "API error", description: String(e?.message || e) });
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const submitComment = async () => {
    if (!auth.token) {
      toast({ title: t.needLoginToComment });
      return;
    }
    try {
      await auth.authAxios.post(`${API}/comments`, { entity_type: "news", entity_id: id, text: commentText });
      setCommentText("");
      await load();
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    }
  };

  if (!item) {
    return (
      <div data-testid="news-detail-loading" className="text-sm text-muted-foreground">
        Loading…
      </div>
    );
  }

  return (
    <div data-testid="news-detail-page" className="space-y-6">
      <Card className="rounded-2xl bg-card/70">
        <CardHeader>
          <CardTitle data-testid="news-detail-title">{localizedField(lang, item.title_ru, item.title_en, item.title_fr, item.title_es, item.title_zh)}</CardTitle>
          <CardDescription data-testid="news-detail-meta">
            {new Date(item.published_at).toLocaleString()} {item.source_url ? `• ${item.source_url}` : ""}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div data-testid="news-detail-body" className="prose prose-zinc max-w-none dark:prose-invert">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {localizedField(lang, item.body_ru, item.body_en, item.body_fr, item.body_es, item.body_zh)}
            </ReactMarkdown>
          </div>
        </CardContent>
      </Card>

      <CommentsBlock
        langState={langState}
        auth={auth}
        comments={comments}
        commentText={commentText}
        setCommentText={setCommentText}
        onSubmit={submitComment}
        entityTestIdPrefix="news"
      />
    </div>
  );
}

function AnalyticsListPage({ langState }) {
  const { t, lang } = langState;
  const [items, setItems] = useState([]);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await axios.get(`${API}/articles?limit=60&offset=0`);
        setItems(res.data || []);
      } catch (e) {
        toast({ title: "API error", description: String(e?.message || e) });
      }
    };
    load();
  }, []);

  return (
    <div data-testid="analytics-page" className="space-y-5">
      <h1 data-testid="analytics-title" className="text-3xl font-semibold tracking-tight">
        {t.analytics}
      </h1>
      <div data-testid="analytics-grid" className="grid gap-3 sm:grid-cols-2">
        {items.map((a) => (
          <SmallPostCard
            key={a.id}
            href={`/analytics/${a.id}`}
            title={localizedField(lang, a.title_ru, a.title_en, a.title_fr, a.title_es, a.title_zh)}
            subtitle={localizedField(lang, a.excerpt_ru, a.excerpt_en, a.excerpt_fr, a.excerpt_es, a.excerpt_zh)}
            testidPrefix={`analytics-${a.id}`}
          />
        ))}
      </div>
    </div>
  );
}

function AnalyticsDetailPage({ langState, auth }) {
  const { id } = useParams();
  const { lang, t } = langState;
  const [item, setItem] = useState(null);
  const [comments, setComments] = useState([]);
  const [commentText, setCommentText] = useState("");

  const load = async () => {
    try {
      const [a, c] = await Promise.all([
        axios.get(`${API}/articles/${id}`),
        axios.get(`${API}/comments?entity_type=article&entity_id=${encodeURIComponent(id)}`),
      ]);
      setItem(a.data);
      setComments(c.data || []);
    } catch (e) {
      toast({ title: "API error", description: String(e?.message || e) });
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const submitComment = async () => {
    if (!auth.token) {
      toast({ title: t.needLoginToComment });
      return;
    }
    try {
      await auth.authAxios.post(`${API}/comments`, { entity_type: "article", entity_id: id, text: commentText });
      setCommentText("");
      await load();
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    }
  };

  if (!item) {
    return (
      <div data-testid="analytics-detail-loading" className="text-sm text-muted-foreground">
        Loading…
      </div>
    );
  }

  return (
    <div data-testid="analytics-detail-page" className="space-y-6">
      <Card className="rounded-2xl bg-card/70">
        <CardHeader>
          <CardTitle data-testid="analytics-detail-title">{localizedField(lang, item.title_ru, item.title_en, item.title_fr, item.title_es, item.title_zh)}</CardTitle>
          <CardDescription data-testid="analytics-detail-meta">{new Date(item.published_at).toLocaleString()}</CardDescription>
        </CardHeader>
        <CardContent>
          <div data-testid="analytics-detail-body" className="prose prose-zinc max-w-none dark:prose-invert">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {localizedField(lang, item.body_ru, item.body_en, item.body_fr, item.body_es, item.body_zh)}
            </ReactMarkdown>
          </div>
        </CardContent>
      </Card>

      <CommentsBlock
        langState={langState}
        auth={auth}
        comments={comments}
        commentText={commentText}
        setCommentText={setCommentText}
        onSubmit={submitComment}
        entityTestIdPrefix="article"
      />
    </div>
  );
}

function CommentsBlock({ langState, auth, comments, commentText, setCommentText, onSubmit, entityTestIdPrefix }) {
  const { t } = langState;
  return (
    <Card className="rounded-2xl bg-card/70">
      <CardHeader>
        <CardTitle data-testid={`${entityTestIdPrefix}-comments-title`}>{t.comments}</CardTitle>
        <CardDescription data-testid={`${entityTestIdPrefix}-comments-subtitle`}>
          {auth.token ? t.writeComment : t.needLoginToComment}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div data-testid={`${entityTestIdPrefix}-comments-list`} className="space-y-3">
          {comments.length === 0 ? (
            <div data-testid={`${entityTestIdPrefix}-comments-empty`} className="text-sm text-muted-foreground">
              —
            </div>
          ) : (
            comments.map((c) => (
              <div
                key={c.id}
                data-testid={`${entityTestIdPrefix}-comment-${c.id}`}
                className="rounded-xl border bg-background/60 px-3 py-3"
              >
                <div className="flex items-center justify-between gap-2">
                  <div data-testid={`${entityTestIdPrefix}-comment-author-${c.id}`} className="text-sm font-semibold">
                    {c.user_display_name}
                  </div>
                  <div data-testid={`${entityTestIdPrefix}-comment-time-${c.id}`} className="text-xs text-muted-foreground">
                    {new Date(c.created_at).toLocaleString()}
                  </div>
                </div>
                <div data-testid={`${entityTestIdPrefix}-comment-text-${c.id}`} className="mt-2 text-sm">
                  {c.text}
                </div>
              </div>
            ))
          )}
        </div>

        <div className="space-y-2">
          <Textarea
            data-testid={`${entityTestIdPrefix}-comment-input`}
            value={commentText}
            onChange={(e) => setCommentText(e.target.value)}
            placeholder={t.commentPlaceholder}
            className="min-h-24 rounded-2xl"
          />
          <div className="flex justify-end">
            <Button data-testid={`${entityTestIdPrefix}-comment-submit-button`} className="h-10 rounded-full" onClick={onSubmit}>
              {t.send}
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function LoginPage({ langState, auth }) {
  const { t } = langState;
  const nav = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const submit = async () => {
    try {
      await auth.login(email, password);
      toast({ title: "OK" });
      nav("/");
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    }
  };

  return (
    <div data-testid="login-page" className="mx-auto max-w-md space-y-4">
      <h1 data-testid="login-title" className="text-3xl font-semibold tracking-tight">
        {t.login}
      </h1>
      <Card className="rounded-2xl bg-card/70">
        <CardContent className="space-y-3 pt-6">
          <div className="space-y-1">
            <div data-testid="login-email-label" className="text-sm text-muted-foreground">
              {t.email}
            </div>
            <Input data-testid="login-email-input" value={email} onChange={(e) => setEmail(e.target.value)} className="h-10 rounded-full" />
          </div>
          <div className="space-y-1">
            <div data-testid="login-password-label" className="text-sm text-muted-foreground">
              {t.password}
            </div>
            <Input
              data-testid="login-password-input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="h-10 rounded-full"
            />
          </div>
          <Button data-testid="login-submit-button" className="h-10 w-full rounded-full" onClick={submit}>
            {t.signIn}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}

function RegisterPage({ langState, auth }) {
  const { t } = langState;
  const nav = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");

  const submit = async () => {
    try {
      await auth.register(email, password, displayName);
      toast({ title: "OK" });
      nav("/");
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    }
  };

  return (
    <div data-testid="register-page" className="mx-auto max-w-md space-y-4">
      <h1 data-testid="register-title" className="text-3xl font-semibold tracking-tight">
        {t.register}
      </h1>
      <Card className="rounded-2xl bg-card/70">
        <CardContent className="space-y-3 pt-6">
          <div className="space-y-1">
            <div data-testid="register-display-name-label" className="text-sm text-muted-foreground">
              {t.displayName}
            </div>
            <Input
              data-testid="register-display-name-input"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="h-10 rounded-full"
            />
          </div>
          <div className="space-y-1">
            <div data-testid="register-email-label" className="text-sm text-muted-foreground">
              {t.email}
            </div>
            <Input data-testid="register-email-input" value={email} onChange={(e) => setEmail(e.target.value)} className="h-10 rounded-full" />
          </div>
          <div className="space-y-1">
            <div data-testid="register-password-label" className="text-sm text-muted-foreground">
              {t.password}
            </div>
            <Input
              data-testid="register-password-input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="h-10 rounded-full"
            />
          </div>
          <Button data-testid="register-submit-button" className="h-10 w-full rounded-full" onClick={submit}>
            {t.createAccount}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}

function AdminPage({ langState, auth }) {
  const { t } = langState;
  const [mode, setMode] = useState("news");
  const [list, setList] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [form, setForm] = useState({
    title_ru: "",
    title_en: "",
    summary_ru: "",
    summary_en: "",
    body_ru: "",
    body_en: "",
    source_url: "",
    excerpt_ru: "",
    excerpt_en: "",
    tags: "",
  });
  const [refreshing, setRefreshing] = useState(false);
  const [importingNews, setImportingNews] = useState(false);
  const [generatingArticles, setGeneratingArticles] = useState(false);
  const [providerKeys, setProviderKeys] = useState({ opinion_apikey_set: false, futuur_token_set: false });
  const [opinionKeyInput, setOpinionKeyInput] = useState("");
  const [futuurTokenInput, setFutuurTokenInput] = useState("");

  const loadList = async () => {
    try {
      const res = await axios.get(`${API}/${mode === "news" ? "news" : "articles"}?limit=100&offset=0`);
      setList(res.data || []);
    } catch (e) {
      toast({ title: "API error", description: String(e?.message || e) });
    }
  };

  const loadKeys = async () => {
    try {
      const res = await auth.authAxios.get(`${API}/admin/provider-keys`);
      setProviderKeys(res.data);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadList();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode]);

  useEffect(() => {
    loadKeys();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [auth.me?.is_admin]);

  const selectItem = (item) => {
    setSelectedId(item.id);
    setForm({
      title_ru: item.title_ru || "",
      title_en: item.title_en || "",
      summary_ru: item.summary_ru || "",
      summary_en: item.summary_en || "",
      body_ru: item.body_ru || "",
      body_en: item.body_en || "",
      source_url: item.source_url || "",
      excerpt_ru: item.excerpt_ru || "",
      excerpt_en: item.excerpt_en || "",
      tags: (item.tags || []).join(", "),
    });
  };

  const clear = () => {
    setSelectedId("");
    setForm({
      title_ru: "",
      title_en: "",
      summary_ru: "",
      summary_en: "",
      body_ru: "",
      body_en: "",
      source_url: "",
      excerpt_ru: "",
      excerpt_en: "",
      tags: "",
    });
  };

  const save = async () => {
    try {
      const tags = form.tags
        .split(",")
        .map((x) => x.trim())
        .filter(Boolean);

      if (mode === "news") {
        const payload = {
          title_ru: form.title_ru,
          title_en: form.title_en,
          summary_ru: form.summary_ru,
          summary_en: form.summary_en,
          body_ru: form.body_ru,
          body_en: form.body_en,
          source_url: form.source_url,
          tags,
        };
        if (selectedId) {
          await auth.authAxios.put(`${API}/news/${selectedId}`, payload);
        } else {
          await auth.authAxios.post(`${API}/news`, payload);
        }
      } else {
        const payload = {
          title_ru: form.title_ru,
          title_en: form.title_en,
          excerpt_ru: form.excerpt_ru,
          excerpt_en: form.excerpt_en,
          body_ru: form.body_ru,
          body_en: form.body_en,
          tags,
        };
        if (selectedId) {
          await auth.authAxios.put(`${API}/articles/${selectedId}`, payload);
        } else {
          await auth.authAxios.post(`${API}/articles`, payload);
        }
      }

      toast({ title: "Saved" });
      clear();
      await loadList();
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    }
  };

  const del = async () => {
    if (!selectedId) return;
    try {
      if (mode === "news") await auth.authAxios.delete(`${API}/news/${selectedId}`);
      else await auth.authAxios.delete(`${API}/articles/${selectedId}`);
      toast({ title: "Deleted" });
      clear();
      await loadList();
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    }
  };

  const refreshMarkets = async () => {
    setRefreshing(true);
    try {
      await auth.authAxios.post(`${API}/markets/refresh`, { provider: null });
      toast({ title: "Markets refreshed" });
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    } finally {
      setRefreshing(false);
    }
  };

  const saveProviderKeys = async () => {
    try {
      const res = await auth.authAxios.put(`${API}/admin/provider-keys`, {
        opinion_apikey: opinionKeyInput,
        futuur_token: futuurTokenInput,
      });
      setProviderKeys(res.data);
      setOpinionKeyInput("");
      setFutuurTokenInput("");
      toast({ title: t.keysSaved });
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    }
  };

  const importNews = async () => {
    setImportingNews(true);
    try {
      await auth.authAxios.post(`${API}/admin/news/import`, { limit: 10 });
      toast({ title: langState.lang === "ru" ? "Новости импортированы" : "News imported" });
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    } finally {
      setImportingNews(false);
    }
  };

  const generateArticles = async () => {
    setGeneratingArticles(true);
    try {
      await auth.authAxios.post(`${API}/admin/articles/generate-real`);
      toast({ title: langState.lang === "ru" ? "5 статей сгенерировано" : "5 articles generated" });
      await loadList();
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    } finally {
      setGeneratingArticles(false);
    }
  };

  const translateMarkets = async () => {
    try {
      toast({ title: langState.lang === "ru" ? "Перевод рынков..." : "Translating markets..." });
      await auth.authAxios.post(`${API}/admin/markets/translate`);
      toast({ title: langState.lang === "ru" ? "Рынки переведены" : "Markets translated" });
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    }
  };

  return (
    <div data-testid="admin-page" className="space-y-5">
      <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 data-testid="admin-title" className="text-3xl font-semibold tracking-tight">
            {t.admin}
          </h1>
          <p data-testid="admin-subtitle" className="mt-1 text-sm text-muted-foreground">
            {auth.me?.display_name} • {auth.me?.email}
          </p>
        </div>
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center flex-wrap">
          <Button
            data-testid="admin-refresh-markets-button"
            className="h-10 rounded-full"
            onClick={refreshMarkets}
            disabled={refreshing}
          >
            {t.refreshMarkets}
          </Button>
          <Button
            data-testid="admin-translate-markets-button"
            variant="secondary"
            className="h-10 rounded-full"
            onClick={translateMarkets}
          >
            {langState.lang === "ru" ? "Перевести рынки" : "Translate markets"}
          </Button>
          <Button
            data-testid="admin-import-news-button"
            variant="secondary"
            className="h-10 rounded-full"
            onClick={importNews}
            disabled={importingNews}
          >
            {langState.lang === "ru" ? "Импорт новостей" : "Import news"}
          </Button>
          <Button
            data-testid="admin-generate-articles-button"
            variant="secondary"
            className="h-10 rounded-full"
            onClick={generateArticles}
            disabled={generatingArticles}
          >
            {langState.lang === "ru" ? "5 аналитических статей" : "5 analytics articles"}
          </Button>
        </div>
      </div>

      <Card className="rounded-2xl bg-card/70">
        <CardHeader>
          <CardTitle data-testid="admin-provider-keys-title">{t.providerKeys}</CardTitle>
          <CardDescription data-testid="admin-provider-keys-subtitle">
            {providerKeys.opinion_apikey_set ? "Opinion API key: set" : "Opinion API key: not set"} • {providerKeys.futuur_token_set ? "Futuur token: set" : "Futuur token: not set"}
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-2">
          <div className="flex flex-col gap-2 md:flex-row md:items-center">
            <Input
              data-testid="admin-opinion-apikey-input"
              value={opinionKeyInput}
              onChange={(e) => setOpinionKeyInput(e.target.value)}
              placeholder={t.opinionApiKey}
              className="h-10 rounded-full"
            />
            <Input
              data-testid="admin-futuur-token-input"
              value={futuurTokenInput}
              onChange={(e) => setFutuurTokenInput(e.target.value)}
              placeholder="Futuur Bearer token"
              className="h-10 rounded-full"
            />
            <Button data-testid="admin-save-provider-keys-button" className="h-10 rounded-full" onClick={saveProviderKeys}>
              {t.saveKeys}
            </Button>
          </div>
        </CardContent>
      </Card>

      <Tabs value={mode} onValueChange={setMode} className="w-full">
        <TabsList data-testid="admin-tabs-list" className="grid w-full grid-cols-3 rounded-full">
          <TabsTrigger data-testid="admin-tab-news" value="news" className="rounded-full">
            {t.news}
          </TabsTrigger>
          <TabsTrigger data-testid="admin-tab-articles" value="articles" className="rounded-full">
            {t.analytics}
          </TabsTrigger>
          <TabsTrigger data-testid="admin-tab-markets" value="markets" className="rounded-full">
            {t.markets}
          </TabsTrigger>
        </TabsList>
        <TabsContent value="news" className="mt-4">
          <AdminEditor
            mode="news"
            langState={langState}
            list={list}
            selectedId={selectedId}
            form={form}
            setForm={setForm}
            onSelect={selectItem}
            onClear={clear}
            onSave={save}
            onDelete={del}
          />
        </TabsContent>
        <TabsContent value="articles" className="mt-4">
          <AdminEditor
            mode="articles"
            langState={langState}
            list={list}
            selectedId={selectedId}
            form={form}
            setForm={setForm}
            onSelect={selectItem}
            onClear={clear}
            onSave={save}
            onDelete={del}
          />
        </TabsContent>
        <TabsContent value="markets" className="mt-4">
          <AdminMarketsTab langState={langState} auth={auth} />
        </TabsContent>
      </Tabs>
    </div>
  );
}

function AdminMarketsTab({ langState, auth }) {
  const { t, lang } = langState;
  const [markets, setMarkets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showAddForm, setShowAddForm] = useState(false);
  const [newMarket, setNewMarket] = useState({
    provider: "polymarket",
    title: "",
    title_ru: "",
    url: "",
    yes_price: "",
    status: "active",
    is_featured: false,
  });

  const loadMarkets = async () => {
    setLoading(true);
    try {
      const res = await auth.authAxios.get(`${API}/admin/markets/list?limit=100`);
      setMarkets(res.data || []);
    } catch (e) {
      toast({ title: "Error", description: String(e?.message || e) });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMarkets();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleAddMarket = async () => {
    try {
      const payload = {
        provider: newMarket.provider,
        title: newMarket.title,
        title_ru: newMarket.title_ru || null,
        title_en: newMarket.title,
        url: newMarket.url,
        yes_price: newMarket.yes_price ? parseFloat(newMarket.yes_price) : null,
        status: newMarket.status,
        is_featured: newMarket.is_featured,
      };
      await auth.authAxios.post(`${API}/admin/markets`, payload);
      toast({ title: lang === "ru" ? "Рынок добавлен" : "Market added" });
      setShowAddForm(false);
      setNewMarket({
        provider: "polymarket",
        title: "",
        title_ru: "",
        url: "",
        yes_price: "",
        status: "active",
        is_featured: false,
      });
      await loadMarkets();
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    }
  };

  const handleDeleteMarket = async (marketId) => {
    if (!window.confirm(lang === "ru" ? "Удалить рынок?" : "Delete this market?")) return;
    try {
      await auth.authAxios.delete(`${API}/admin/markets/${marketId}`);
      toast({ title: lang === "ru" ? "Рынок удалён" : "Market deleted" });
      await loadMarkets();
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    }
  };

  const handleToggleFeatured = async (marketId) => {
    try {
      await auth.authAxios.post(`${API}/admin/markets/${marketId}/feature`);
      toast({ title: lang === "ru" ? "Статус изменён" : "Featured status toggled" });
      await loadMarkets();
    } catch (e) {
      toast({ title: "Error", description: String(e?.response?.data?.detail || e?.message || e) });
    }
  };

  const providers = ["polymarket", "kalshi", "opinion", "manifold", "futuur"];

  return (
    <div className="space-y-4">
      {/* Add Market Form */}
      <Card className="rounded-2xl bg-card/70">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle data-testid="admin-markets-add-title">
                {lang === "ru" ? "Ручное управление рынками" : "Manual Market Management"}
              </CardTitle>
              <CardDescription>
                {lang === "ru" ? "Добавьте, удалите или выделите рынки для главной страницы" : "Add, delete, or feature markets on homepage"}
              </CardDescription>
            </div>
            <Button
              data-testid="admin-markets-toggle-add-form"
              variant={showAddForm ? "secondary" : "default"}
              className="h-10 rounded-full"
              onClick={() => setShowAddForm(!showAddForm)}
            >
              {showAddForm ? (lang === "ru" ? "Отмена" : "Cancel") : (lang === "ru" ? "Добавить рынок" : "Add Market")}
            </Button>
          </div>
        </CardHeader>
        {showAddForm && (
          <CardContent className="space-y-3">
            <div className="grid gap-3 md:grid-cols-2">
              <div className="space-y-1">
                <label className="text-xs text-muted-foreground">{lang === "ru" ? "Провайдер" : "Provider"}</label>
                <select
                  data-testid="admin-markets-provider-select"
                  value={newMarket.provider}
                  onChange={(e) => setNewMarket((s) => ({ ...s, provider: e.target.value }))}
                  className="flex h-10 w-full rounded-full border border-input bg-background px-4 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                >
                  {providers.map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs text-muted-foreground">{lang === "ru" ? "Статус" : "Status"}</label>
                <select
                  data-testid="admin-markets-status-select"
                  value={newMarket.status}
                  onChange={(e) => setNewMarket((s) => ({ ...s, status: e.target.value }))}
                  className="flex h-10 w-full rounded-full border border-input bg-background px-4 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                >
                  <option value="active">active</option>
                  <option value="closed">closed</option>
                  <option value="pending">pending</option>
                </select>
              </div>
            </div>
            <div className="space-y-1">
              <label className="text-xs text-muted-foreground">{lang === "ru" ? "Название (EN)" : "Title (EN)"}</label>
              <Input
                data-testid="admin-markets-title-input"
                value={newMarket.title}
                onChange={(e) => setNewMarket((s) => ({ ...s, title: e.target.value }))}
                placeholder="e.g. Will Bitcoin reach $100k?"
                className="h-10 rounded-full"
              />
            </div>
            <div className="space-y-1">
              <label className="text-xs text-muted-foreground">{lang === "ru" ? "Название (RU)" : "Title (RU)"}</label>
              <Input
                data-testid="admin-markets-title-ru-input"
                value={newMarket.title_ru}
                onChange={(e) => setNewMarket((s) => ({ ...s, title_ru: e.target.value }))}
                placeholder="Достигнет ли Bitcoin $100k?"
                className="h-10 rounded-full"
              />
            </div>
            <div className="space-y-1">
              <label className="text-xs text-muted-foreground">{lang === "ru" ? "URL рынка" : "Market URL"}</label>
              <Input
                data-testid="admin-markets-url-input"
                value={newMarket.url}
                onChange={(e) => setNewMarket((s) => ({ ...s, url: e.target.value }))}
                placeholder="https://polymarket.com/event/..."
                className="h-10 rounded-full"
              />
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              <div className="space-y-1">
                <label className="text-xs text-muted-foreground">{lang === "ru" ? "Цена YES (0-1)" : "YES Price (0-1)"}</label>
                <Input
                  data-testid="admin-markets-yes-price-input"
                  type="number"
                  step="0.01"
                  min="0"
                  max="1"
                  value={newMarket.yes_price}
                  onChange={(e) => setNewMarket((s) => ({ ...s, yes_price: e.target.value }))}
                  placeholder="0.65"
                  className="h-10 rounded-full"
                />
              </div>
              <div className="flex items-end">
                <label className="flex items-center gap-2 text-sm">
                  <input
                    data-testid="admin-markets-featured-checkbox"
                    type="checkbox"
                    checked={newMarket.is_featured}
                    onChange={(e) => setNewMarket((s) => ({ ...s, is_featured: e.target.checked }))}
                    className="h-4 w-4"
                  />
                  {lang === "ru" ? "На главную (Featured)" : "Featured on Homepage"}
                </label>
              </div>
            </div>
            <Button
              data-testid="admin-markets-submit-button"
              className="h-10 w-full rounded-full"
              onClick={handleAddMarket}
              disabled={!newMarket.title || !newMarket.url}
            >
              {lang === "ru" ? "Добавить рынок" : "Add Market"}
            </Button>
          </CardContent>
        )}
      </Card>

      {/* Markets List */}
      <Card className="rounded-2xl bg-card/70">
        <CardHeader>
          <CardTitle data-testid="admin-markets-list-title">
            {lang === "ru" ? `Все рынки (${markets.length})` : `All Markets (${markets.length})`}
          </CardTitle>
          <CardDescription>
            {lang === "ru" ? "Нажмите на звезду чтобы показать на главной" : "Click star to feature on homepage"}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div data-testid="admin-markets-loading" className="text-sm text-muted-foreground">
              {lang === "ru" ? "Загрузка..." : "Loading..."}
            </div>
          ) : (
            <div data-testid="admin-markets-list" className="max-h-[500px] space-y-2 overflow-auto pr-1">
              {markets.map((m) => (
                <div
                  key={m.id}
                  data-testid={`admin-market-item-${m.id}`}
                  className={`flex items-center justify-between gap-3 rounded-xl border px-3 py-3 ${
                    m.is_featured ? "bg-yellow-50 dark:bg-yellow-900/20 border-yellow-200 dark:border-yellow-800" : "bg-background/60"
                  }`}
                >
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-muted-foreground">{m.provider}</span>
                      {m.is_manual && (
                        <Badge variant="outline" className="text-xs">manual</Badge>
                      )}
                      {m.is_featured && (
                        <Badge variant="secondary" className="bg-yellow-200 dark:bg-yellow-800 text-yellow-800 dark:text-yellow-200 text-xs">
                          {lang === "ru" ? "На главной" : "Featured"}
                        </Badge>
                      )}
                    </div>
                    <div className="text-sm font-semibold truncate mt-1">{m.title}</div>
                    {m.yes_price != null && (
                      <div className="text-xs text-muted-foreground mt-1">YES {Math.round(m.yes_price * 100)}%</div>
                    )}
                  </div>
                  <div className="flex items-center gap-1">
                    <Button
                      data-testid={`admin-market-feature-${m.id}`}
                      variant="ghost"
                      size="sm"
                      className={`h-8 w-8 p-0 rounded-full ${m.is_featured ? "text-yellow-600" : "text-muted-foreground"}`}
                      onClick={() => handleToggleFeatured(m.id)}
                      title={lang === "ru" ? "На главную" : "Toggle featured"}
                    >
                      {m.is_featured ? "★" : "☆"}
                    </Button>
                    <Button
                      data-testid={`admin-market-delete-${m.id}`}
                      variant="ghost"
                      size="sm"
                      className="h-8 w-8 p-0 rounded-full text-destructive hover:text-destructive"
                      onClick={() => handleDeleteMarket(m.id)}
                      title={lang === "ru" ? "Удалить" : "Delete"}
                    >
                      ✕
                    </Button>
                  </div>
                </div>
              ))}
              {markets.length === 0 && (
                <div className="text-sm text-muted-foreground text-center py-8">
                  {lang === "ru" ? "Рынков пока нет" : "No markets yet"}
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function AdminEditor({ mode, langState, list, selectedId, form, setForm, onSelect, onClear, onSave, onDelete }) {
  const { t } = langState;
  const isNews = mode === "news";

  return (
    <div className="grid gap-4 lg:grid-cols-12">
      <div className="lg:col-span-5">
        <Card className="rounded-2xl bg-card/70">
          <CardHeader>
            <CardTitle data-testid="admin-list-title">{isNews ? t.news : t.analytics}</CardTitle>
            <CardDescription data-testid="admin-list-subtitle">{selectedId ? "Editing" : "Create new"}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            <div data-testid="admin-list" className="max-h-[520px] space-y-2 overflow-auto pr-1">
              {list.map((item) => (
                <button
                  key={item.id}
                  data-testid={`admin-list-item-${item.id}`}
                  onClick={() => onSelect(item)}
                  className={`w-full rounded-xl border px-3 py-3 text-left transition-colors hover:bg-muted ${
                    selectedId === item.id ? "bg-muted" : "bg-background/60"
                  }`}
                >
                  <div className="text-sm font-semibold">{item.title_ru}</div>
                  <div className="mt-1 line-clamp-2 text-xs text-muted-foreground">{isNews ? item.summary_ru : item.excerpt_ru}</div>
                </button>
              ))}
            </div>
            <div className="flex gap-2 pt-2">
              <Button data-testid="admin-clear-button" variant="secondary" className="h-10 flex-1 rounded-full" onClick={onClear}>
                New
              </Button>
              <Button data-testid="admin-delete-button" variant="destructive" className="h-10 flex-1 rounded-full" onClick={onDelete}>
                {t.deletePost}
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="lg:col-span-7">
        <Card className="rounded-2xl bg-card/70">
          <CardHeader>
            <CardTitle data-testid="admin-editor-title">{selectedId ? (isNews ? "Edit news" : "Edit article") : isNews ? "Create news" : "Create article"}</CardTitle>
            <CardDescription data-testid="admin-editor-subtitle">RU/EN fields</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Input
              data-testid="admin-title-ru-input"
              value={form.title_ru}
              onChange={(e) => setForm((s) => ({ ...s, title_ru: e.target.value }))}
              placeholder={t.titleRu}
              className="h-10 rounded-full"
            />
            <Input
              data-testid="admin-title-en-input"
              value={form.title_en}
              onChange={(e) => setForm((s) => ({ ...s, title_en: e.target.value }))}
              placeholder={t.titleEn}
              className="h-10 rounded-full"
            />

            {isNews ? (
              <>
                <Input
                  data-testid="admin-summary-ru-input"
                  value={form.summary_ru}
                  onChange={(e) => setForm((s) => ({ ...s, summary_ru: e.target.value }))}
                  placeholder={t.summaryRu}
                  className="h-10 rounded-full"
                />
                <Input
                  data-testid="admin-summary-en-input"
                  value={form.summary_en}
                  onChange={(e) => setForm((s) => ({ ...s, summary_en: e.target.value }))}
                  placeholder={t.summaryEn}
                  className="h-10 rounded-full"
                />
                <Input
                  data-testid="admin-source-url-input"
                  value={form.source_url}
                  onChange={(e) => setForm((s) => ({ ...s, source_url: e.target.value }))}
                  placeholder={t.sourceUrl}
                  className="h-10 rounded-full"
                />
              </>
            ) : (
              <>
                <Input
                  data-testid="admin-excerpt-ru-input"
                  value={form.excerpt_ru}
                  onChange={(e) => setForm((s) => ({ ...s, excerpt_ru: e.target.value }))}
                  placeholder={t.excerptRu}
                  className="h-10 rounded-full"
                />
                <Input
                  data-testid="admin-excerpt-en-input"
                  value={form.excerpt_en}
                  onChange={(e) => setForm((s) => ({ ...s, excerpt_en: e.target.value }))}
                  placeholder={t.excerptEn}
                  className="h-10 rounded-full"
                />
              </>
            )}

            <Textarea
              data-testid="admin-body-ru-input"
              value={form.body_ru}
              onChange={(e) => setForm((s) => ({ ...s, body_ru: e.target.value }))}
              placeholder={t.bodyRu}
              className="min-h-36 rounded-2xl"
            />
            <Textarea
              data-testid="admin-body-en-input"
              value={form.body_en}
              onChange={(e) => setForm((s) => ({ ...s, body_en: e.target.value }))}
              placeholder={t.bodyEn}
              className="min-h-36 rounded-2xl"
            />

            <Input
              data-testid="admin-tags-input"
              value={form.tags}
              onChange={(e) => setForm((s) => ({ ...s, tags: e.target.value }))}
              placeholder={t.tags}
              className="h-10 rounded-full"
            />

            <div className="flex gap-2">
              <Button data-testid="admin-save-button" className="h-10 flex-1 rounded-full" onClick={onSave}>
                {selectedId ? t.editPost : t.createPost}
              </Button>
              <Button data-testid="admin-preview-button" variant="secondary" className="h-10 flex-1 rounded-full" onClick={() => {}}>
                Preview
              </Button>
            </div>

            <div className="rounded-2xl border bg-background/60 p-4">
              <div data-testid="admin-preview-title" className="text-sm font-semibold">
                Preview
              </div>
              <div data-testid="admin-preview-body" className="prose prose-zinc mt-2 max-w-none dark:prose-invert">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{form.body_ru || ""}</ReactMarkdown>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function NotFound() {
  return (
    <div data-testid="not-found" className="text-sm text-muted-foreground">
      Not found
    </div>
  );
}

function RequireAdmin({ auth, children }) {
  if (!auth.me) {
    return (
      <div data-testid="require-admin-not-logged" className="text-sm text-muted-foreground">
        Please login.
      </div>
    );
  }
  if (!auth.me.is_admin) {
    return (
      <div data-testid="require-admin-not-admin" className="text-sm text-muted-foreground">
        Admin only.
      </div>
    );
  }
  return children;
}

function App() {
  const langState = useLang();
  const auth = useAuth();

  return (
    <BrowserRouter>
      <Shell langState={langState} auth={auth}>
        <Routes>
          <Route path="/" element={<HomePage langState={langState} />} />
          <Route path="/markets" element={<MarketsPage langState={langState} />} />
          <Route path="/markets/:id" element={<MarketDetailPage langState={langState} auth={auth} />} />
          <Route path="/news" element={<NewsListPage langState={langState} />} />
          <Route path="/news/:id" element={<NewsDetailPage langState={langState} auth={auth} />} />
          <Route path="/analytics" element={<AnalyticsListPage langState={langState} />} />
          <Route path="/analytics/:id" element={<AnalyticsDetailPage langState={langState} auth={auth} />} />
          <Route path="/login" element={<LoginPage langState={langState} auth={auth} />} />
          <Route path="/register" element={<RegisterPage langState={langState} auth={auth} />} />
          <Route
            path="/admin"
            element={
              <RequireAdmin auth={auth}>
                <AdminPage langState={langState} auth={auth} />
              </RequireAdmin>
            }
          />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Shell>
    </BrowserRouter>
  );
}

export default App;
