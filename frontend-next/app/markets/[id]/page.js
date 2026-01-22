import Link from 'next/link';
import { API_URL, localizedField, translations } from '@/lib/utils';

// Generate static params for SSG (top markets)
export async function generateStaticParams() {
  try {
    const res = await fetch(`${API_URL}/markets?limit=100`);
    if (!res.ok) return [];
    const markets = await res.json();
    return markets.map((m) => ({ id: m.id }));
  } catch {
    return [];
  }
}

// Generate metadata for SEO
export async function generateMetadata({ params }) {
  try {
    const res = await fetch(`${API_URL}/markets/${params.id}?lang=en`);
    if (!res.ok) return { title: 'Market - Forecast Insight' };
    const market = await res.json();
    return {
      title: `${market.title} - Forecast Insight`,
      description: `${market.title}. Provider: ${market.provider}. Current YES price: ${market.yes_price != null ? Math.round(market.yes_price * 100) + '%' : 'N/A'}`,
      openGraph: {
        title: market.title,
        description: `Prediction market from ${market.provider}`,
      },
    };
  } catch {
    return { title: 'Market - Forecast Insight' };
  }
}

async function getMarketData(id, lang = 'en') {
  try {
    const res = await fetch(`${API_URL}/markets/${id}?lang=${lang}`, { next: { revalidate: 60 } });
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

export default async function MarketPage({ params, searchParams }) {
  const lang = searchParams?.lang || 'en';
  const market = await getMarketData(params.id, lang);
  const t = translations[lang] || translations.en;

  if (!market) {
    return (
      <main className="container mx-auto px-4 py-8">
        <h1 className="text-2xl font-semibold">Market not found</h1>
        <Link href="/markets" className="text-sm text-muted-foreground hover:underline">← Back to markets</Link>
      </main>
    );
  }

  const displayTitle = localizedField(
    lang,
    market.title_ru,
    market.title_en || market.title,
    market.title_fr,
    market.title_es,
    market.title_zh,
    market.title_hi
  ) || market.title;

  return (
    <main className="container mx-auto px-4 py-8">
      {/* Nav */}
      <nav className="flex items-center gap-6 mb-8">
        <Link href="/" className="text-sm hover:underline">Forecast Insight</Link>
        <Link href="/markets" className="text-sm hover:underline">{t.markets}</Link>
        <Link href="/news" className="text-sm hover:underline">{t.news}</Link>
        <Link href="/analytics" className="text-sm hover:underline">{t.analytics}</Link>
        <div className="ml-auto flex gap-2">
          <Link href={`/markets/${params.id}?lang=en`} className={`text-xs px-2 py-1 rounded ${lang === 'en' ? 'bg-foreground text-background' : 'bg-muted'}`}>EN</Link>
          <Link href={`/markets/${params.id}?lang=ru`} className={`text-xs px-2 py-1 rounded ${lang === 'ru' ? 'bg-foreground text-background' : 'bg-muted'}`}>RU</Link>
        </div>
      </nav>

      {/* Breadcrumb */}
      <div className="mb-6">
        <Link href="/markets" className="text-sm text-muted-foreground hover:underline">← {t.allMarkets}</Link>
      </div>

      {/* Market Details */}
      <article className="max-w-3xl">
        <div className="flex items-center gap-3 mb-4">
          <span className="rounded-full bg-muted px-3 py-1 text-xs">{market.provider}</span>
          <span className="rounded-full bg-secondary px-3 py-1 text-xs">{market.status}</span>
        </div>

        <h1 className="text-3xl font-semibold mb-6">{displayTitle}</h1>

        {/* Prices */}
        <div className="flex gap-6 mb-8">
          <div className="rounded-2xl border bg-card p-6 flex-1">
            <div className="text-sm text-muted-foreground mb-1">{t.yes}</div>
            <div className="text-4xl font-bold text-green-600">
              {market.yes_price != null ? `${Math.round(market.yes_price * 100)}%` : '—'}
            </div>
          </div>
          <div className="rounded-2xl border bg-card p-6 flex-1">
            <div className="text-sm text-muted-foreground mb-1">{t.no}</div>
            <div className="text-4xl font-bold text-red-500">
              {market.no_price != null ? `${Math.round(market.no_price * 100)}%` : '—'}
            </div>
          </div>
        </div>

        {/* Open on Provider */}
        {market.url && (
          <div className="mb-8">
            <a
              href={market.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 rounded-full bg-foreground text-background px-6 py-3 text-sm font-medium hover:opacity-90 transition-opacity"
            >
              {t.openOnSite} →
            </a>
          </div>
        )}

        {/* Meta */}
        <div className="text-sm text-muted-foreground space-y-1">
          {market.category && <p>Category: {market.category}</p>}
          {market.volume_24h && <p>24h Volume: ${market.volume_24h.toLocaleString()}</p>}
          {market.liquidity && <p>Liquidity: ${market.liquidity.toLocaleString()}</p>}
          {market.fetched_at && <p>{t.fetchedAt}: {new Date(market.fetched_at).toLocaleString()}</p>}
        </div>
      </article>
    </main>
  );
}
