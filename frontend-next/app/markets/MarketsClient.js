'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Navbar } from '@/components/Navbar';
import { useLang } from '@/contexts/LangContext';
import { localizedField } from '@/lib/utils';

const PROVIDERS = ['polymarket', 'kalshi', 'opinion', 'manifold', 'futuur'];

export function MarketsClient({ initialMarkets }) {
  const { t, lang } = useLang();
  const [provider, setProvider] = useState('');
  const [search, setSearch] = useState('');

  const filteredMarkets = initialMarkets.filter((m) => {
    if (provider && m.provider !== provider) return false;
    if (search) {
      const title = localizedField(lang, m.title_ru, m.title_en || m.title, m.title_fr, m.title_es, m.title_zh, m.title_hi).toLowerCase();
      if (!title.includes(search.toLowerCase())) return false;
    }
    return true;
  });

  return (
    <main className="container mx-auto px-4 py-8">
      <Navbar />

      <h1 className="text-3xl font-semibold mb-6">{t.allMarkets}</h1>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-8">
        <button
          onClick={() => setProvider('')}
          className={`rounded-full px-4 py-2 text-sm ${!provider ? 'bg-foreground text-background' : 'bg-muted hover:bg-muted/80'}`}
        >
          {t.all}
        </button>
        {PROVIDERS.map(p => (
          <button
            key={p}
            onClick={() => setProvider(p)}
            className={`rounded-full px-4 py-2 text-sm capitalize ${provider === p ? 'bg-foreground text-background' : 'bg-muted hover:bg-muted/80'}`}
          >
            {p}
          </button>
        ))}
        
        <input
          type="text"
          placeholder={t.search + '...'}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="ml-auto flex h-10 rounded-full border border-input bg-background px-4 text-sm focus:outline-none focus:ring-2 focus:ring-ring w-64"
        />
      </div>

      {/* Markets Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {filteredMarkets.map((market) => {
          const title = localizedField(lang, market.title_ru, market.title_en || market.title, market.title_fr, market.title_es, market.title_zh, market.title_hi);
          return (
            <Link 
              key={market.id} 
              href={`/markets/${market.id}`}
              className="block rounded-2xl border bg-card/70 p-4 hover:bg-card transition-colors"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <div className="text-xs text-muted-foreground capitalize">{market.provider}</div>
                  <div className="mt-1 line-clamp-2 text-sm font-semibold">{title}</div>
                </div>
                <div className="rounded-full bg-muted px-2 py-1 text-xs text-muted-foreground whitespace-nowrap">
                  {market.yes_price != null ? `${t.yes} ${Math.round(market.yes_price * 100)}%` : "—"}
                </div>
              </div>
              <div className="mt-3">
                <span className="rounded-full bg-secondary px-2 py-1 text-xs">{market.status}</span>
              </div>
            </Link>
          );
        })}
      </div>

      {filteredMarkets.length === 0 && (
        <div className="text-center py-12 text-muted-foreground">
          {t.noResults}
        </div>
      )}
    </main>
  );
}
