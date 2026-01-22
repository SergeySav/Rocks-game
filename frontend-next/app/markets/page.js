import Link from 'next/link';
import { API_URL, localizedField, translations } from '@/lib/utils';

export const metadata = {
  title: 'All Markets - Forecast Insight',
  description: 'Browse prediction markets from Polymarket, Kalshi, Opinion.trade, Manifold and Futuur.',
};

async function getMarkets(lang = 'en') {
  try {
    const res = await fetch(`${API_URL}/markets?limit=100&lang=${lang}`, { next: { revalidate: 60 } });
    if (!res.ok) return [];
    return res.json();
  } catch {
    return [];
  }
}

export default async function MarketsPage({ searchParams }) {
  const lang = searchParams?.lang || 'en';
  const provider = searchParams?.provider || '';
  const markets = await getMarkets(lang);
  const t = translations[lang] || translations.en;

  const filteredMarkets = provider 
    ? markets.filter(m => m.provider === provider)
    : markets;

  const providers = ['polymarket', 'kalshi', 'opinion', 'manifold', 'futuur'];

  return (
    <main className="container mx-auto px-4 py-8">
      {/* Nav */}
      <nav className="flex items-center gap-6 mb-8">
        <Link href="/" className="text-sm hover:underline">Forecast Insight</Link>
        <Link href="/markets" className="text-sm font-semibold">{t.markets}</Link>
        <Link href="/news" className="text-sm hover:underline">{t.news}</Link>
        <Link href="/analytics" className="text-sm hover:underline">{t.analytics}</Link>
        <div className="ml-auto flex gap-2">
          <Link href={`/markets?lang=en${provider ? `&provider=${provider}` : ''}`} className={`text-xs px-2 py-1 rounded ${lang === 'en' ? 'bg-foreground text-background' : 'bg-muted'}`}>EN</Link>
          <Link href={`/markets?lang=ru${provider ? `&provider=${provider}` : ''}`} className={`text-xs px-2 py-1 rounded ${lang === 'ru' ? 'bg-foreground text-background' : 'bg-muted'}`}>RU</Link>
        </div>
      </nav>

      <h1 className="text-3xl font-semibold mb-6">{t.allMarkets}</h1>

      {/* Provider Filter */}
      <div className="flex flex-wrap gap-2 mb-8">
        <Link 
          href={`/markets?lang=${lang}`}
          className={`rounded-full px-4 py-2 text-sm ${!provider ? 'bg-foreground text-background' : 'bg-muted hover:bg-muted/80'}`}
        >
          All
        </Link>
        {providers.map(p => (
          <Link 
            key={p}
            href={`/markets?lang=${lang}&provider=${p}`}
            className={`rounded-full px-4 py-2 text-sm capitalize ${provider === p ? 'bg-foreground text-background' : 'bg-muted hover:bg-muted/80'}`}
          >
            {p}
          </Link>
        ))}
      </div>

      {/* Markets Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {filteredMarkets.map((market) => {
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
            <Link 
              key={market.id} 
              href={`/markets/${market.id}?lang=${lang}`}
              className="block rounded-2xl border bg-card/70 p-4 hover:bg-card transition-colors"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <div className="text-xs text-muted-foreground capitalize">{market.provider}</div>
                  <div className="mt-1 line-clamp-2 text-sm font-semibold">{displayTitle}</div>
                </div>
                <div className="rounded-full bg-muted px-2 py-1 text-xs text-muted-foreground whitespace-nowrap">
                  {market.yes_price != null ? `${t.yes} ${Math.round(market.yes_price * 100)}%` : "—"}
                </div>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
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
