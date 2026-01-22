'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { Navbar } from '@/components/Navbar';
import { useAuth } from '@/contexts/AuthContext';
import { useLang } from '@/contexts/LangContext';
import { localizedField, formatDate, API_URL } from '@/lib/utils';

export function MarketDetailClient({ market, initialComments }) {
  const { t, lang } = useLang();
  const { user, authFetch } = useAuth();
  const [comments, setComments] = useState(initialComments);
  const [commentText, setCommentText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [loadingComments, setLoadingComments] = useState(false);

  // Reload comments when language changes to get translations
  useEffect(() => {
    if (market?.id && lang !== 'en') {
      loadCommentsWithTranslation();
    }
  }, [lang, market?.id]);

  const loadCommentsWithTranslation = async () => {
    if (!market?.id) return;
    setLoadingComments(true);
    try {
      const res = await fetch(`${API_URL}/markets/${market.id}/comments?lang=${lang}`);
      if (res.ok) {
        const data = await res.json();
        setComments(data);
      }
    } catch (error) {
      console.error('Failed to load comments:', error);
    } finally {
      setLoadingComments(false);
    }
  };

  if (!market) {
    return (
      <main className="container mx-auto px-4 py-8">
        <Navbar />
        <div className="text-center py-12">
          <h1 className="text-2xl font-semibold mb-4">Market not found</h1>
          <Link href="/markets" className="text-muted-foreground hover:underline">← {t.back}</Link>
        </div>
      </main>
    );
  }

  const title = localizedField(lang, market.title_ru, market.title_en || market.title, market.title_fr, market.title_es, market.title_zh, market.title_hi);

  const handleSubmitComment = async (e) => {
    e.preventDefault();
    if (!commentText.trim() || !user) return;
    
    setSubmitting(true);
    try {
      const res = await authFetch(`${API_URL}/markets/${market.id}/comments`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: commentText }),
      });
      
      if (res.ok) {
        const newComment = await res.json();
        setComments([...comments, newComment]);
        setCommentText('');
      }
    } catch (error) {
      console.error('Failed to submit comment:', error);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="container mx-auto px-4 py-8">
      <Navbar />

      {/* Breadcrumb */}
      <div className="mb-6">
        <Link href="/markets" className="text-sm text-muted-foreground hover:underline">← {t.allMarkets}</Link>
      </div>

      {/* Market Details */}
      <article className="max-w-3xl">
        <div className="flex items-center gap-3 mb-4">
          <span className="rounded-full bg-muted px-3 py-1 text-xs capitalize">{market.provider}</span>
          <span className="rounded-full bg-secondary px-3 py-1 text-xs">{market.status}</span>
        </div>

        <h1 className="text-2xl sm:text-3xl font-semibold mb-6">{title}</h1>

        {/* Prices */}
        <div className="flex gap-4 sm:gap-6 mb-8">
          <div className="rounded-2xl border bg-card p-4 sm:p-6 flex-1">
            <div className="text-sm text-muted-foreground mb-1">{t.yes}</div>
            <div className="text-3xl sm:text-4xl font-bold text-green-600">
              {market.yes_price != null ? `${Math.round(market.yes_price * 100)}%` : '—'}
            </div>
          </div>
          <div className="rounded-2xl border bg-card p-4 sm:p-6 flex-1">
            <div className="text-sm text-muted-foreground mb-1">{t.no}</div>
            <div className="text-3xl sm:text-4xl font-bold text-red-500">
              {market.no_price != null ? `${Math.round(market.no_price * 100)}%` : '—'}
            </div>
          </div>
        </div>

        {/* Open on Provider */}
        {market.url && (
          <div className="mb-8">
            <a
              href={market.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 rounded-full bg-foreground text-background px-6 py-3 text-sm font-medium hover:opacity-90 transition-opacity"
            >
              {t.openOnSite} →
            </a>
          </div>
        )}

        {/* Meta */}
        <div className="text-sm text-muted-foreground space-y-1 mb-8">
          {market.category && <p>{t.provider}: {market.category}</p>}
          {market.volume_24h && <p>24h Volume: ${market.volume_24h.toLocaleString()}</p>}
          {market.liquidity && <p>Liquidity: ${market.liquidity.toLocaleString()}</p>}
          {market.fetched_at && <p>{t.fetchedAt}: {formatDate(market.fetched_at, lang)}</p>}
        </div>

        {/* Comments Section */}
        <div className="border-t pt-8">
          <h2 className="text-xl font-semibold mb-4">{t.comments} ({comments.length})</h2>
          
          {/* Comment Form */}
          {user ? (
            <form onSubmit={handleSubmitComment} className="mb-6">
              <textarea
                value={commentText}
                onChange={(e) => setCommentText(e.target.value)}
                placeholder={t.commentPlaceholder}
                rows={3}
                className="w-full rounded-xl border border-input bg-background px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring resize-none"
              />
              <button
                type="submit"
                disabled={submitting || !commentText.trim()}
                className="mt-2 rounded-full bg-foreground text-background px-6 py-2 text-sm font-medium hover:opacity-90 transition-opacity disabled:opacity-50"
              >
                {submitting ? t.loading : t.send}
              </button>
            </form>
          ) : (
            <p className="text-sm text-muted-foreground mb-6">
              {t.needLoginToComment} <Link href="/login" className="underline">{t.login}</Link>
            </p>
          )}
          
          {/* Comments List */}
          <div className="space-y-4">
            {comments.map((comment) => (
              <div key={comment.id} className="rounded-xl border bg-card/50 p-4">
                <div className="flex items-center gap-2 mb-2">
                  <span className="font-semibold text-sm">{comment.user_display_name || comment.author_name || 'Anonymous'}</span>
                  <span className="text-xs text-muted-foreground">
                    {formatDate(comment.created_at, lang)}
                  </span>
                </div>
                <p className="text-sm">{comment.text_translated || comment.text}</p>
                {comment.text_translated && comment.text !== comment.text_translated && (
                  <p className="text-xs text-muted-foreground mt-1 italic">
                    {lang === 'ru' ? 'Оригинал' : 'Original'}: {comment.text}
                  </p>
                )}
              </div>
            ))}
            
            {comments.length === 0 && (
              <p className="text-sm text-muted-foreground">{t.noResults}</p>
            )}
          </div>
        </div>
      </article>
    </main>
  );
}
