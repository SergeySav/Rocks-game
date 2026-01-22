import { API_URL } from '@/lib/utils';
import { AnalyticsListClient } from './AnalyticsListClient';

export const metadata = {
  title: 'Analytics - Forecast Insight',
  description: 'In-depth analytics and articles about prediction markets.',
};

async function getArticles() {
  try {
    const res = await fetch(`${API_URL}/articles?limit=100`, { next: { revalidate: 60 } });
    if (!res.ok) return [];
    return res.json();
  } catch {
    return [];
  }
}

export default async function AnalyticsPage() {
  const articles = await getArticles();
  return <AnalyticsListClient initialArticles={articles} />;
}
