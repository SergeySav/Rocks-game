import Link from 'next/link';
import { API_URL, localizedField, translations } from '@/lib/utils';

// Server-side data fetching
async function getHomeData() {
  try {
    const [marketsRes, newsRes, articlesRes, statusRes] = await Promise.all([
      fetch(`${API_URL}/home/featured-markets?limit=4&lang=en`, { next: { revalidate: 60 } }),
      fetch(`${API_URL}/news?limit=4`, { next: { revalidate: 60 } }),
      fetch(`${API_URL}/articles?limit=6`, { next: { revalidate: 60 } }),
      fetch(`${API_URL}/providers/status`, { next: { revalidate: 60 } }),
    ]);

    const [markets, news, articles, status] = await Promise.all([
      marketsRes.ok ? marketsRes.json() : [],
      newsRes.ok ? newsRes.json() : [],
      articlesRes.ok ? articlesRes.json() : [],
      statusRes.ok ? statusRes.json() : null,
    ]);

    return { markets, news, articles, status };
  } catch (error) {
    console.error('Failed to fetch home data:', error);
    return { markets: [], news: [], articles: [], status: null };
  }
}

export default async function HomePage() {
  const { markets, news, articles, status } = await getHomeData();
  const t = translations.en;

  return (
    <main className="container mx-auto px-4 py-8">
      {/* Header */}
      <header className="mb-12">
        <nav className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-4">
            <div className="h-10 w-10 rounded-full bg-foreground"></div>
            <div>
              <h1 className="text-lg font-semibold">Forecast Insight</h1>
              <p className="text-xs text-muted-foreground">An information & analytics system powered by prediction markets</p>
            </div>
          </div>
          <div className="flex items-center gap-6">
            <Link href="/" className="text-sm hover:underline">Forecast Insight</Link>
            <Link href="/markets" className="text-sm hover:underline">{t.markets}</Link>
            <Link href="/news" className="text-sm hover:underline">{t.news}</Link>
            <Link href="/analytics" className="text-sm hover:underline">{t.analytics}</Link>
          </div>
        </nav>

        {/* Hero */}
        <div className="text-center py-16">
          <h1 className="text-5xl font-semibold tracking-tight mb-4">Forecast Insight</h1>
          <p className="text-lg text-muted-foreground">
            Prediction markets aggregator. Analytics, markets and news — from Polymarket, Kalshi, Opinion.trade, Manifold & Futuur.
          </p>
        </div>
      </header>

      {/* Latest Analytics */}
      <section className="mb-12">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold">{t.latestAnalytics}</h2>
          <Link href="/analytics" className="text-sm text-muted-foreground hover:underline">{t.allAnalytics} →</Link>
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {articles.slice(0, 6).map((article) => (
            <Link 
              key={article.id} 
              href={`/analytics/${article.id}`}
              className="block rounded-2xl border bg-card/70 p-4 hover:bg-card transition-colors"
            >
              <h3 className="font-semibold line-clamp-2">{article.title_en || article.title_ru}</h3>
              <p className="mt-2 text-sm text-muted-foreground line-clamp-2">
                {article.excerpt_en || article.excerpt_ru}
              </p>
            </Link>
          ))}
        </div>
      </section>

      {/* Trending Markets */}
      <section className="mb-12">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold">{t.trendingMarkets}</h2>
          <Link href="/markets" className="text-sm text-muted-foreground hover:underline">{t.allMarkets} →</Link>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {markets.slice(0, 4).map((market) => (
            <Link 
              key={market.id} 
              href={`/markets/${market.id}`}
              className="block rounded-2xl border bg-card/70 p-4 hover:bg-card transition-colors"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="text-xs text-muted-foreground">{market.provider}</div>
                  <div className="mt-1 line-clamp-2 text-sm font-semibold">{market.title}</div>
                </div>
                <div className="rounded-full bg-muted px-2 py-1 text-xs text-muted-foreground">
                  {market.yes_price != null ? `YES ${Math.round(market.yes_price * 100)}%` : "—"}
                </div>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                <span className="rounded-full bg-secondary px-2 py-1 text-xs">{market.status}</span>
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* Latest News */}
      <section className="mb-12">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold">{t.latestNews}</h2>
          <Link href="/news" className="text-sm text-muted-foreground hover:underline">{t.allNews} →</Link>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {news.slice(0, 4).map((item) => (
            <Link 
              key={item.id} 
              href={`/news/${item.id}`}
              className="block rounded-2xl border bg-card/70 p-4 hover:bg-card transition-colors"
            >
              <h3 className="text-sm font-semibold line-clamp-2">{item.title_en || item.title_ru}</h3>
              <p className="mt-1 text-sm text-muted-foreground line-clamp-2">
                {item.summary_en || item.summary_ru}
              </p>
            </Link>
          ))}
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
        <p>© 2026 Forecast Insight</p>
        <p className="mt-2">
          <a href="https://polymarket.com" className="hover:underline">Polymarket</a> • 
          <a href="https://kalshi.com" className="hover:underline"> Kalshi</a> • 
          <a href="https://opinion.trade" className="hover:underline"> Opinion.trade</a> • 
          <a href="https://manifold.markets" className="hover:underline"> Manifold</a> • 
          <a href="https://futuur.com" className="hover:underline"> Futuur</a>
        </p>
      </footer>
    </main>
  );
}
