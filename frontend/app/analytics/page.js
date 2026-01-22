import { AnalyticsListClient } from './AnalyticsListClient';

export const metadata = {
  title: 'Analytics - Forecast Insight',
  description: 'In-depth analytics and articles about prediction markets.',
};

export const dynamic = 'force-dynamic';

const SERVER_API_URL = 'http://localhost:8001/api';

async function getArticles() {
  try {
    const res = await fetch(`${SERVER_API_URL}/articles?limit=100`, { cache: 'no-store' });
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
