'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Navbar } from '@/components/Navbar';
import { useAuth } from '@/contexts/AuthContext';
import { useLang } from '@/contexts/LangContext';
import { API_URL } from '@/lib/utils';

export default function AdminPage() {
  const router = useRouter();
  const { user, loading: authLoading, authFetch } = useAuth();
  const { t, lang } = useLang();
  
  const [activeTab, setActiveTab] = useState('markets');
  const [markets, setMarkets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showAddForm, setShowAddForm] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  
  const [newMarket, setNewMarket] = useState({
    provider: 'polymarket',
    title: '',
    title_ru: '',
    url: '',
    yes_price: '',
    status: 'active',
    is_featured: false,
  });

  useEffect(() => {
    if (!authLoading && (!user || !user.is_admin)) {
      router.push('/login');
    }
  }, [user, authLoading, router]);

  useEffect(() => {
    if (user?.is_admin) {
      loadMarkets();
    }
  }, [user]);

  const loadMarkets = async () => {
    setLoading(true);
    try {
      const res = await authFetch(`${API_URL}/admin/markets/list?limit=200`);
      if (res.ok) {
        const data = await res.json();
        setMarkets(data || []);
      }
    } catch (error) {
      console.error('Failed to load markets:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleRefreshMarkets = async () => {
    setRefreshing(true);
    try {
      await authFetch(`${API_URL}/markets/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider: null }),
      });
      await loadMarkets();
    } catch (error) {
      console.error('Failed to refresh markets:', error);
    } finally {
      setRefreshing(false);
    }
  };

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
      
      const res = await authFetch(`${API_URL}/admin/markets`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      
      if (res.ok) {
        setShowAddForm(false);
        setNewMarket({
          provider: 'polymarket',
          title: '',
          title_ru: '',
          url: '',
          yes_price: '',
          status: 'active',
          is_featured: false,
        });
        await loadMarkets();
      }
    } catch (error) {
      console.error('Failed to add market:', error);
    }
  };

  const handleDeleteMarket = async (marketId) => {
    if (!window.confirm(lang === 'ru' ? 'Удалить рынок?' : 'Delete this market?')) return;
    
    try {
      await authFetch(`${API_URL}/admin/markets/${marketId}`, { method: 'DELETE' });
      await loadMarkets();
    } catch (error) {
      console.error('Failed to delete market:', error);
    }
  };

  const handleToggleFeatured = async (marketId) => {
    try {
      await authFetch(`${API_URL}/admin/markets/${marketId}/feature`, { method: 'POST' });
      await loadMarkets();
    } catch (error) {
      console.error('Failed to toggle featured:', error);
    }
  };

  if (authLoading || !user?.is_admin) {
    return (
      <main className="container mx-auto px-4 py-8">
        <Navbar />
        <div className="text-center py-12">{t.loading}</div>
      </main>
    );
  }

  const providers = ['polymarket', 'kalshi', 'opinion', 'manifold', 'futuur'];

  return (
    <main className="container mx-auto px-4 py-8">
      <Navbar />

      <div className="flex items-center justify-between mb-6">
        <h1 className="text-3xl font-semibold">{t.admin}</h1>
        <button
          onClick={handleRefreshMarkets}
          disabled={refreshing}
          className="rounded-full bg-foreground text-background px-4 py-2 text-sm font-medium hover:opacity-90 disabled:opacity-50"
        >
          {refreshing ? t.loading : (lang === 'ru' ? 'Обновить рынки' : 'Refresh Markets')}
        </button>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 mb-6">
        {['markets', 'news', 'articles'].map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`rounded-full px-4 py-2 text-sm ${activeTab === tab ? 'bg-foreground text-background' : 'bg-muted'}`}
          >
            {tab === 'markets' ? t.markets : tab === 'news' ? t.news : t.analytics}
          </button>
        ))}
      </div>

      {activeTab === 'markets' && (
        <div className="space-y-4">
          {/* Add Market Form */}
          <div className="rounded-2xl border bg-card/70 p-4">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="font-semibold">
                  {lang === 'ru' ? 'Ручное управление рынками' : 'Manual Market Management'}
                </h2>
                <p className="text-sm text-muted-foreground">
                  {lang === 'ru' ? 'Добавьте, удалите или выделите рынки' : 'Add, delete, or feature markets'}
                </p>
              </div>
              <button
                onClick={() => setShowAddForm(!showAddForm)}
                className={`rounded-full px-4 py-2 text-sm ${showAddForm ? 'bg-muted' : 'bg-foreground text-background'}`}
              >
                {showAddForm ? (lang === 'ru' ? 'Отмена' : 'Cancel') : (lang === 'ru' ? 'Добавить рынок' : 'Add Market')}
              </button>
            </div>

            {showAddForm && (
              <div className="space-y-3 border-t pt-4">
                <div className="grid gap-3 md:grid-cols-2">
                  <div>
                    <label className="text-xs text-muted-foreground">{lang === 'ru' ? 'Провайдер' : 'Provider'}</label>
                    <select
                      value={newMarket.provider}
                      onChange={(e) => setNewMarket({ ...newMarket, provider: e.target.value })}
                      className="mt-1 w-full h-10 rounded-full border px-4 text-sm bg-background"
                    >
                      {providers.map((p) => <option key={p} value={p}>{p}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs text-muted-foreground">{lang === 'ru' ? 'Статус' : 'Status'}</label>
                    <select
                      value={newMarket.status}
                      onChange={(e) => setNewMarket({ ...newMarket, status: e.target.value })}
                      className="mt-1 w-full h-10 rounded-full border px-4 text-sm bg-background"
                    >
                      <option value="active">active</option>
                      <option value="closed">closed</option>
                    </select>
                  </div>
                </div>
                <div>
                  <label className="text-xs text-muted-foreground">{lang === 'ru' ? 'Название (EN)' : 'Title (EN)'}</label>
                  <input
                    value={newMarket.title}
                    onChange={(e) => setNewMarket({ ...newMarket, title: e.target.value })}
                    className="mt-1 w-full h-10 rounded-full border px-4 text-sm bg-background"
                    placeholder="Will Bitcoin reach $100k?"
                  />
                </div>
                <div>
                  <label className="text-xs text-muted-foreground">{lang === 'ru' ? 'Название (RU)' : 'Title (RU)'}</label>
                  <input
                    value={newMarket.title_ru}
                    onChange={(e) => setNewMarket({ ...newMarket, title_ru: e.target.value })}
                    className="mt-1 w-full h-10 rounded-full border px-4 text-sm bg-background"
                    placeholder="Достигнет ли Bitcoin $100k?"
                  />
                </div>
                <div>
                  <label className="text-xs text-muted-foreground">{lang === 'ru' ? 'URL рынка' : 'Market URL'}</label>
                  <input
                    value={newMarket.url}
                    onChange={(e) => setNewMarket({ ...newMarket, url: e.target.value })}
                    className="mt-1 w-full h-10 rounded-full border px-4 text-sm bg-background"
                    placeholder="https://polymarket.com/event/..."
                  />
                </div>
                <div className="grid gap-3 md:grid-cols-2">
                  <div>
                    <label className="text-xs text-muted-foreground">{lang === 'ru' ? 'Цена YES (0-1)' : 'YES Price (0-1)'}</label>
                    <input
                      type="number"
                      step="0.01"
                      min="0"
                      max="1"
                      value={newMarket.yes_price}
                      onChange={(e) => setNewMarket({ ...newMarket, yes_price: e.target.value })}
                      className="mt-1 w-full h-10 rounded-full border px-4 text-sm bg-background"
                      placeholder="0.65"
                    />
                  </div>
                  <div className="flex items-end">
                    <label className="flex items-center gap-2 text-sm">
                      <input
                        type="checkbox"
                        checked={newMarket.is_featured}
                        onChange={(e) => setNewMarket({ ...newMarket, is_featured: e.target.checked })}
                        className="h-4 w-4"
                      />
                      {lang === 'ru' ? 'На главную (Featured)' : 'Featured on Homepage'}
                    </label>
                  </div>
                </div>
                <button
                  onClick={handleAddMarket}
                  disabled={!newMarket.title || !newMarket.url}
                  className="w-full h-10 rounded-full bg-foreground text-background font-medium disabled:opacity-50"
                >
                  {lang === 'ru' ? 'Добавить рынок' : 'Add Market'}
                </button>
              </div>
            )}
          </div>

          {/* Markets List */}
          <div className="rounded-2xl border bg-card/70 p-4">
            <h2 className="font-semibold mb-4">
              {lang === 'ru' ? `Все рынки (${markets.length})` : `All Markets (${markets.length})`}
            </h2>
            
            {loading ? (
              <p className="text-sm text-muted-foreground">{t.loading}</p>
            ) : (
              <div className="max-h-[500px] space-y-2 overflow-auto">
                {markets.map((m) => (
                  <div
                    key={m.id}
                    className={`flex items-center justify-between gap-3 rounded-xl border px-3 py-3 ${
                      m.is_featured ? 'bg-yellow-50 dark:bg-yellow-900/20 border-yellow-200 dark:border-yellow-800' : 'bg-background/60'
                    }`}
                  >
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-muted-foreground">{m.provider}</span>
                        {m.is_featured && (
                          <span className="rounded-full bg-yellow-200 dark:bg-yellow-800 px-2 py-0.5 text-xs">
                            {lang === 'ru' ? 'На главной' : 'Featured'}
                          </span>
                        )}
                      </div>
                      <div className="text-sm font-semibold truncate mt-1">{m.title}</div>
                      {m.yes_price != null && (
                        <div className="text-xs text-muted-foreground mt-1">YES {Math.round(m.yes_price * 100)}%</div>
                      )}
                    </div>
                    <div className="flex items-center gap-1">
                      <button
                        onClick={() => handleToggleFeatured(m.id)}
                        className={`h-8 w-8 rounded-full ${m.is_featured ? 'text-yellow-600' : 'text-muted-foreground'} hover:bg-muted`}
                        title={lang === 'ru' ? 'На главную' : 'Toggle featured'}
                      >
                        {m.is_featured ? '★' : '☆'}
                      </button>
                      <button
                        onClick={() => handleDeleteMarket(m.id)}
                        className="h-8 w-8 rounded-full text-destructive hover:bg-muted"
                        title={lang === 'ru' ? 'Удалить' : 'Delete'}
                      >
                        ✕
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'news' && (
        <div className="rounded-2xl border bg-card/70 p-4">
          <p className="text-muted-foreground">{lang === 'ru' ? 'Управление новостями скоро будет доступно' : 'News management coming soon'}</p>
        </div>
      )}

      {activeTab === 'articles' && (
        <div className="rounded-2xl border bg-card/70 p-4">
          <p className="text-muted-foreground">{lang === 'ru' ? 'Управление статьями скоро будет доступно' : 'Articles management coming soon'}</p>
        </div>
      )}
    </main>
  );
}
