import { API_URL } from '@/lib/utils';
import { MarketsClient } from './MarketsClient';

export const metadata = {
  title: 'All Markets - Forecast Insight',
  description: 'Browse prediction markets from Polymarket, Kalshi, Opinion.trade, Manifold and Futuur.',
};

// Use internal URL for server-side fetching
const SERVER_API_URL = process.env.NODE_ENV === 'production' 
  ? 'http://localhost:8001/api' 
  : API_URL;

async function getMarkets() {
  try {
    const res = await fetch(`${SERVER_API_URL}/markets?limit=200`, { cache: 'no-store' });
    if (!res.ok) return [];
    return res.json();
  } catch {
    return [];
  }
}

export default async function MarketsPage() {
  const markets = await getMarkets();
  return <MarketsClient initialMarkets={markets} />;
}
