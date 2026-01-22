import { NewsDetailClient } from './NewsDetailClient';

export const dynamic = 'force-dynamic';

const SERVER_API_URL = 'http://localhost:8001/api';

export async function generateMetadata({ params }) {
  const resolvedParams = await params;
  try {
    const res = await fetch(`${SERVER_API_URL}/news/${resolvedParams.id}`, { cache: 'no-store' });
    if (!res.ok) return { title: 'News - Forecast Insight' };
    const item = await res.json();
    return {
      title: `${item.title_en || item.title_ru} - Forecast Insight`,
      description: item.summary_en || item.summary_ru,
    };
  } catch {
    return { title: 'News - Forecast Insight' };
  }
}

async function getNewsItem(id) {
  try {
    const res = await fetch(`${SERVER_API_URL}/news/${id}`, { cache: 'no-store' });
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

export default async function NewsDetailPage({ params }) {
  const resolvedParams = await params;
  const item = await getNewsItem(resolvedParams.id);
  return <NewsDetailClient item={item} />;
}
