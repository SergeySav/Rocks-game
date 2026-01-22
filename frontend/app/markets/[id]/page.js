import { API_URL } from '@/lib/utils';
import { MarketDetailClient } from './MarketDetailClient';

// Make this route fully dynamic (SSR instead of SSG)
export const dynamic = 'force-dynamic';

// Use internal URL for server-side fetching
const SERVER_API_URL = 'http://localhost:8001/api';

// Generate metadata for SEO
export async function generateMetadata({ params }) {
  const resolvedParams = await params;
  const id = resolvedParams.id;
  try {
    const res = await fetch(`${SERVER_API_URL}/markets/${id}?lang=en`, { cache: 'no-store' });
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

async function getMarketData(id) {
  try {
    const [marketRes, commentsRes] = await Promise.all([
      fetch(`${SERVER_API_URL}/markets/${id}?lang=en`, { cache: 'no-store' }),
      fetch(`${SERVER_API_URL}/markets/${id}/comments`, { cache: 'no-store' }),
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
  const resolvedParams = await params;
  const { market, comments } = await getMarketData(resolvedParams.id);
  return <MarketDetailClient market={market} initialComments={comments} />;
}
