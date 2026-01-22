import { API_URL } from '@/lib/utils';
import { MarketsClient } from './MarketsClient';

export const metadata = {
  title: 'All Markets - Forecast Insight',
  description: 'Browse prediction markets from Polymarket, Kalshi, Opinion.trade, Manifold and Futuur.',
};

async function getMarkets() {
  try {
    const res = await fetch(`${API_URL}/markets?limit=200`, { next: { revalidate: 60 } });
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
