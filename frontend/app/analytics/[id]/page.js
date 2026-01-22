import { AnalyticsDetailClient } from './AnalyticsDetailClient';

export const dynamic = 'force-dynamic';

const SERVER_API_URL = 'http://localhost:8001/api';

export async function generateMetadata({ params }) {
  const resolvedParams = await params;
  try {
    const res = await fetch(`${SERVER_API_URL}/articles/${resolvedParams.id}`, { cache: 'no-store' });
    if (!res.ok) return { title: 'Analytics - Forecast Insight' };
    const article = await res.json();
    return {
      title: `${article.title_en || article.title_ru} - Forecast Insight`,
      description: article.excerpt_en || article.excerpt_ru,
    };
  } catch {
    return { title: 'Analytics - Forecast Insight' };
  }
}

async function getArticle(id) {
  try {
    const res = await fetch(`${SERVER_API_URL}/articles/${id}`, { cache: 'no-store' });
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

export default async function AnalyticsDetailPage({ params }) {
  const resolvedParams = await params;
  const article = await getArticle(resolvedParams.id);
  return <AnalyticsDetailClient article={article} />;
}
