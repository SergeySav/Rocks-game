import { API_URL } from '@/lib/utils';
import { HomeClient } from './HomeClient';

// Server-side data fetching with ISR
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
  const data = await getHomeData();
  return <HomeClient initialData={data} />;
}
