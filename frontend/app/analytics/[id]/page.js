import { API_URL } from '@/lib/utils';
import { AnalyticsDetailClient } from './AnalyticsDetailClient';

export async function generateMetadata({ params }) {
  try {
    const res = await fetch(`${API_URL}/articles/${params.id}`);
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
    const res = await fetch(`${API_URL}/articles/${id}`, { next: { revalidate: 60 } });
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

export default async function AnalyticsDetailPage({ params }) {
  const article = await getArticle(params.id);
  return <AnalyticsDetailClient article={article} />;
}
