import { API_URL } from '@/lib/utils';
import { NewsListClient } from './NewsListClient';

export const metadata = {
  title: 'News - Forecast Insight',
  description: 'Latest news about prediction markets and forecasting.',
};

async function getNews() {
  try {
    const res = await fetch(`${API_URL}/news?limit=100`, { next: { revalidate: 60 } });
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
