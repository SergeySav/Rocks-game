'use client';

import Link from 'next/link';
import { Navbar } from '@/components/Navbar';
import { useLang } from '@/contexts/LangContext';
import { localizedField, formatDate } from '@/lib/utils';

export function AnalyticsListClient({ initialArticles }) {
  const { t, lang } = useLang();

  return (
    <main className="container mx-auto px-4 py-8">
      <Navbar />

      <h1 className="text-3xl font-semibold mb-6">{t.allAnalytics}</h1>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {initialArticles.map((article) => {
          const title = localizedField(lang, article.title_ru, article.title_en, article.title_fr, article.title_es, article.title_zh, article.title_hi);
          const excerpt = localizedField(lang, article.excerpt_ru, article.excerpt_en, article.excerpt_fr, article.excerpt_es, article.excerpt_zh, article.excerpt_hi);
          
          return (
            <Link 
              key={article.id} 
              href={`/analytics/${article.id}`}
              className="block rounded-2xl border bg-card/70 p-4 hover:bg-card transition-colors"
            >
              <h3 className="font-semibold line-clamp-2">{title}</h3>
              <p className="mt-2 text-sm text-muted-foreground line-clamp-3">{excerpt}</p>
              <p className="mt-3 text-xs text-muted-foreground">{formatDate(article.published_at, lang)}</p>
            </Link>
          );
        })}
      </div>

      {initialArticles.length === 0 && (
        <div className="text-center py-12 text-muted-foreground">
          {t.noResults}
        </div>
      )}
    </main>
  );
}
