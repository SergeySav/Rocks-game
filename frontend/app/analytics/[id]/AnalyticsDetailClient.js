'use client';

import Link from 'next/link';
import { Navbar } from '@/components/Navbar';
import { useLang } from '@/contexts/LangContext';
import { localizedField, formatDate } from '@/lib/utils';

export function AnalyticsDetailClient({ article }) {
  const { t, lang } = useLang();

  if (!article) {
    return (
      <main className="container mx-auto px-4 py-8">
        <Navbar />
        <div className="text-center py-12">
          <h1 className="text-2xl font-semibold mb-4">Article not found</h1>
          <Link href="/analytics" className="text-muted-foreground hover:underline">← {t.back}</Link>
        </div>
      </main>
    );
  }

  const title = localizedField(lang, article.title_ru, article.title_en, article.title_fr, article.title_es, article.title_zh, article.title_hi);
  const excerpt = localizedField(lang, article.excerpt_ru, article.excerpt_en, article.excerpt_fr, article.excerpt_es, article.excerpt_zh, article.excerpt_hi);
  const body = localizedField(lang, article.body_ru, article.body_en, article.body_fr, article.body_es, article.body_zh, article.body_hi);

  return (
    <main className="container mx-auto px-4 py-8">
      <Navbar />

      {/* Breadcrumb */}
      <div className="mb-6">
        <Link href="/analytics" className="text-sm text-muted-foreground hover:underline">← {t.allAnalytics}</Link>
      </div>

      <article className="max-w-3xl">
        <h1 className="text-2xl sm:text-3xl font-semibold mb-4">{title}</h1>
        
        <div className="text-sm text-muted-foreground mb-6">
          {formatDate(article.published_at, lang)}
        </div>
        
        {excerpt && (
          <p className="text-lg text-muted-foreground mb-6 border-l-4 border-muted pl-4">
            {excerpt}
          </p>
        )}
        
        {body && (
          <div className="prose prose-neutral dark:prose-invert max-w-none">
            {body.split('\n').map((paragraph, idx) => (
              paragraph.trim() ? <p key={idx} className="mb-4">{paragraph}</p> : null
            ))}
          </div>
        )}
        
        {article.tags && article.tags.length > 0 && (
          <div className="mt-8 pt-4 border-t flex flex-wrap gap-2">
            {article.tags.map((tag, idx) => (
              <span key={idx} className="rounded-full bg-muted px-3 py-1 text-xs">{tag}</span>
            ))}
          </div>
        )}
      </article>
    </main>
  );
}
