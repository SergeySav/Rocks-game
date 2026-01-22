'use client';

import Link from 'next/link';
import { Navbar } from '@/components/Navbar';
import { useLang } from '@/contexts/LangContext';
import { localizedField } from '@/lib/utils';

export function HomeClient({ initialData }) {
  const { markets, news, articles, status } = initialData;
  const { t, lang } = useLang();

  return (
    <main className="container mx-auto px-4 py-8">
      <Navbar />

      {/* Hero */}
      <div className="text-center py-12 mb-8">
        <h1 className="text-4xl sm:text-5xl font-semibold tracking-tight mb-4">{t.brand}</h1>
        <p className="text-base sm:text-lg text-muted-foreground max-w-2xl mx-auto">
          {t.tagline}
        </p>
      </div>

      {/* Latest Analytics */}
      <section className="mb-12">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold">{t.latestAnalytics}</h2>
          <Link href="/analytics" className="text-sm text-muted-foreground hover:underline">{t.allAnalytics} →</Link>
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {articles.slice(0, 6).map((article) => {
            const title = localizedField(lang, article.title_ru, article.title_en, article.title_fr, article.title_es, article.title_zh, article.title_hi);
            const excerpt = localizedField(lang, article.excerpt_ru, article.excerpt_en, article.excerpt_fr, article.excerpt_es, article.excerpt_zh, article.excerpt_hi);
            return (
              <Link 
                key={article.id} 
                href={`/analytics/${article.id}`}
                className="block rounded-2xl border bg-card/70 p-4 hover:bg-card transition-colors"
              >
                <h3 className="font-semibold line-clamp-2">{title}</h3>
                <p className="mt-2 text-sm text-muted-foreground line-clamp-2">{excerpt}</p>
              </Link>
            );
          })}
        </div>
      </section>

      {/* Trending Markets */}
      <section className="mb-12">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold">{t.trendingMarkets}</h2>
          <Link href="/markets" className="text-sm text-muted-foreground hover:underline">{t.allMarkets} →</Link>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {markets.slice(0, 4).map((market) => {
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
      </section>

      {/* Latest News */}
      <section className="mb-12">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold">{t.latestNews}</h2>
          <Link href="/news" className="text-sm text-muted-foreground hover:underline">{t.allNews} →</Link>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {news.slice(0, 4).map((item) => {
            const title = localizedField(lang, item.title_ru, item.title_en, item.title_fr, item.title_es, item.title_zh, item.title_hi);
            const summary = localizedField(lang, item.summary_ru, item.summary_en, item.summary_fr, item.summary_es, item.summary_zh, item.summary_hi);
            return (
              <Link 
                key={item.id} 
                href={`/news/${item.id}`}
                className="block rounded-2xl border bg-card/70 p-4 hover:bg-card transition-colors"
              >
                <h3 className="text-sm font-semibold line-clamp-2">{title}</h3>
                <p className="mt-1 text-sm text-muted-foreground line-clamp-2">{summary}</p>
              </Link>
            );
          })}
        </div>
      </section>

      {/* Providers Status */}
      {status && (
        <section className="mb-12">
          <h2 className="text-xl font-semibold mb-4">{t.providersStatus}</h2>
          <div className="flex flex-wrap gap-3">
            {['polymarket', 'kalshi', 'opinion', 'manifold', 'futuur'].map((provider) => {
              const s = status[provider];
              if (!s) return null;
              return (
                <div key={provider} className="flex items-center gap-2 rounded-full border px-3 py-1.5 text-sm">
                  <span className={`h-2 w-2 rounded-full ${s.status === 'ok' ? 'bg-green-500' : 'bg-red-500'}`}></span>
                  <span className="capitalize">{provider}</span>
                  <span className="text-muted-foreground">{s.count}</span>
                </div>
              );
            })}
          </div>
        </section>
      )}

      {/* Footer */}
      <footer className="border-t pt-8 mt-8 text-center text-sm text-muted-foreground">
        <p>© 2026 {t.brand}</p>
        <p className="mt-2">
          <a href="https://polymarket.com" target="_blank" rel="noreferrer" className="hover:underline">Polymarket</a> • 
          <a href="https://kalshi.com" target="_blank" rel="noreferrer" className="hover:underline"> Kalshi</a> • 
          <a href="https://opinion.trade" target="_blank" rel="noreferrer" className="hover:underline"> Opinion.trade</a> • 
          <a href="https://manifold.markets" target="_blank" rel="noreferrer" className="hover:underline"> Manifold</a> • 
          <a href="https://futuur.com" target="_blank" rel="noreferrer" className="hover:underline"> Futuur</a>
        </p>
      </footer>
    </main>
  );
}
