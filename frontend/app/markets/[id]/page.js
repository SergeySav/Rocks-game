import { API_URL } from '@/lib/utils';
import { MarketDetailClient } from './MarketDetailClient';

// Allow dynamic params for markets not generated at build time
export const dynamicParams = true;

// Generate static params for SSG
export async function generateStaticParams() {
  try {
    const res = await fetch(`${API_URL}/markets?limit=200`);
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
      description: `${market.title}. Provider: ${market.provider}. YES: ${market.yes_price != null ? Math.round(market.yes_price * 100) + '%' : 'N/A'}`,
      openGraph: {
        title: market.title,
        description: `Prediction market from ${market.provider}`,
      },
    };
  } catch {
    return { title: 'Market - Forecast Insight' };
  }
}

// Use internal URL for server-side fetching
const SERVER_API_URL = process.env.NODE_ENV === 'production' 
  ? 'http://localhost:8001/api' 
  : API_URL;

async function getMarketData(id) {
  try {
    const [marketRes, commentsRes] = await Promise.all([
      fetch(`${SERVER_API_URL}/markets/${id}?lang=en`, { 
        next: { revalidate: 60 },
        cache: 'no-store'
      }),
      fetch(`${SERVER_API_URL}/markets/${id}/comments`, { 
        next: { revalidate: 30 },
        cache: 'no-store'
      }),
    ]);
    
    const market = marketRes.ok ? await marketRes.json() : null;
    const comments = commentsRes.ok ? await commentsRes.json() : [];
    
    return { market, comments };
  } catch (error) {
    console.error('Failed to fetch market:', error);
    return { market: null, comments: [] };
  }
}

export default async function MarketPage({ params }) {
  const { market, comments } = await getMarketData(params.id);
  return <MarketDetailClient market={market} initialComments={comments} />;
}
