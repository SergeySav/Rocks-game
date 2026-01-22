'use client';

import Link from 'next/link';
import { Navbar } from '@/components/Navbar';
import { useLang } from '@/contexts/LangContext';
import { localizedField, formatDate } from '@/lib/utils';

export function NewsDetailClient({ item }) {
  const { t, lang } = useLang();

  if (!item) {
    return (
      <main className="container mx-auto px-4 py-8">
        <Navbar />
        <div className="text-center py-12">
          <h1 className="text-2xl font-semibold mb-4">News not found</h1>
          <Link href="/news" className="text-muted-foreground hover:underline">← {t.back}</Link>
        </div>
      </main>
    );
  }

  const title = localizedField(lang, item.title_ru, item.title_en, item.title_fr, item.title_es, item.title_zh, item.title_hi);
  const summary = localizedField(lang, item.summary_ru, item.summary_en, item.summary_fr, item.summary_es, item.summary_zh, item.summary_hi);
  const body = localizedField(lang, item.body_ru, item.body_en, item.body_fr, item.body_es, item.body_zh, item.body_hi);

  return (
    <main className="container mx-auto px-4 py-8">
      <Navbar />

      {/* Breadcrumb */}
      <div className="mb-6">
        <Link href="/news" className="text-sm text-muted-foreground hover:underline">← {t.allNews}</Link>
      </div>

      <article className="max-w-3xl">
        <h1 className="text-2xl sm:text-3xl font-semibold mb-4">{title}</h1>
        
        <div className="text-sm text-muted-foreground mb-6">
          {formatDate(item.published_at, lang)}
        </div>
        
        {summary && (
          <p className="text-lg text-muted-foreground mb-6 border-l-4 border-muted pl-4">
            {summary}
          </p>
        )}
        
        {body && (
          <div className="prose prose-neutral dark:prose-invert max-w-none">
            {body.split('\n').map((paragraph, idx) => (
              <p key={idx} className="mb-4">{paragraph}</p>
            ))}
          </div>
        )}
        
        {item.source_url && (
          <div className="mt-8 pt-4 border-t">
            <a 
              href={item.source_url} 
              target="_blank" 
              rel="noopener noreferrer"
              className="text-sm text-muted-foreground hover:underline"
            >
              Source →
            </a>
          </div>
        )}
      </article>
    </main>
  );
}
