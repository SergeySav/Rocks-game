'use client';

import Link from 'next/link';
import { Navbar } from '@/components/Navbar';
import { useLang } from '@/contexts/LangContext';
import { localizedField, formatDate } from '@/lib/utils';

export function NewsListClient({ initialNews }) {
  const { t, lang } = useLang();

  return (
    <main className="container mx-auto px-4 py-8">
      <Navbar />

      <h1 className="text-3xl font-semibold mb-6">{t.allNews}</h1>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {initialNews.map((item) => {
          const title = localizedField(lang, item.title_ru, item.title_en, item.title_fr, item.title_es, item.title_zh, item.title_hi);
          const summary = localizedField(lang, item.summary_ru, item.summary_en, item.summary_fr, item.summary_es, item.summary_zh, item.summary_hi);
          
          return (
            <Link 
              key={item.id} 
              href={`/news/${item.id}`}
              className="block rounded-2xl border bg-card/70 p-4 hover:bg-card transition-colors"
            >
              <h3 className="font-semibold line-clamp-2">{title}</h3>
              <p className="mt-2 text-sm text-muted-foreground line-clamp-3">{summary}</p>
              <p className="mt-3 text-xs text-muted-foreground">{formatDate(item.published_at, lang)}</p>
            </Link>
          );
        })}
      </div>

      {initialNews.length === 0 && (
        <div className="text-center py-12 text-muted-foreground">
          {t.noResults}
        </div>
      )}
    </main>
  );
}
