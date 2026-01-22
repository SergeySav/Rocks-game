import { NewsListClient } from './NewsListClient';

export const metadata = {
  title: 'News - Forecast Insight',
  description: 'Latest news about prediction markets and forecasting.',
};

export const dynamic = 'force-dynamic';

const SERVER_API_URL = 'http://localhost:8001/api';

async function getNews() {
  try {
    const res = await fetch(`${SERVER_API_URL}/news?limit=100`, { cache: 'no-store' });
    if (!res.ok) return [];
    return res.json();
  } catch {
    return [];
  }
}

export default async function NewsPage() {
  const news = await getNews();
  return <NewsListClient initialNews={news} />;
}
