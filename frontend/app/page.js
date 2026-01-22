import { API_URL } from '@/lib/utils';
import { HomeClient } from './HomeClient';

// Make this route dynamic
export const dynamic = 'force-dynamic';

// Use internal URL for server-side fetching
const SERVER_API_URL = 'http://localhost:8001/api';

// Server-side data fetching
async function getHomeData() {
  try {
    const [marketsRes, newsRes, articlesRes, statusRes] = await Promise.all([
      fetch(`${SERVER_API_URL}/home/featured-markets?limit=4&lang=en`, { cache: 'no-store' }),
      fetch(`${SERVER_API_URL}/news?limit=4`, { cache: 'no-store' }),
      fetch(`${SERVER_API_URL}/articles?limit=6`, { cache: 'no-store' }),
      fetch(`${SERVER_API_URL}/providers/status`, { cache: 'no-store' }),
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
  const data = await getHomeData();
  return <HomeClient initialData={data} />;
}
