'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useAuth } from '@/contexts/AuthContext';
import { useLang } from '@/contexts/LangContext';

export function Navbar() {
  const pathname = usePathname();
  const { user, logout, loading } = useAuth();
  const { lang, setLang, t, SUPPORTED_LANGS } = useLang();

  const isActive = (path) => pathname === path;

  return (
    <nav className="flex items-center justify-between mb-8 flex-wrap gap-4">
      <div className="flex items-center gap-4">
        <Link href="/" className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-full bg-foreground"></div>
          <div>
            <h1 className="text-lg font-semibold">{t.brand}</h1>
            <p className="text-xs text-muted-foreground hidden sm:block">{t.tagline}</p>
          </div>
        </Link>
      </div>
      
      <div className="flex items-center gap-4 flex-wrap">
        {/* Main Navigation */}
        <div className="flex items-center gap-4">
          <Link 
            href="/markets" 
            className={`text-sm hover:underline ${isActive('/markets') ? 'font-semibold' : ''}`}
          >
            {t.markets}
          </Link>
          <Link 
            href="/news" 
            className={`text-sm hover:underline ${isActive('/news') ? 'font-semibold' : ''}`}
          >
            {t.news}
          </Link>
          <Link 
            href="/analytics" 
            className={`text-sm hover:underline ${isActive('/analytics') ? 'font-semibold' : ''}`}
          >
            {t.analytics}
          </Link>
        </div>

        {/* Separator */}
        <div className="h-4 w-px bg-border hidden sm:block"></div>

        {/* Language Selector */}
        <select
          value={lang}
          onChange={(e) => setLang(e.target.value)}
          className="text-xs bg-muted rounded-full px-2 py-1 border-0 cursor-pointer"
        >
          {SUPPORTED_LANGS.map((l) => (
            <option key={l} value={l}>{l.toUpperCase()}</option>
          ))}
        </select>

        {/* Auth */}
        {!loading && (
          <div className="flex items-center gap-2">
            {user ? (
              <>
                {user.is_admin && (
                  <Link 
                    href="/admin" 
                    className={`text-sm hover:underline ${isActive('/admin') ? 'font-semibold' : ''}`}
                  >
                    {t.admin}
                  </Link>
                )}
                <button
                  onClick={logout}
                  className="text-sm text-muted-foreground hover:underline"
                >
                  {t.logout}
                </button>
              </>
            ) : (
              <>
                <Link 
                  href="/login" 
                  className="text-sm hover:underline"
                >
                  {t.login}
                </Link>
                <Link 
                  href="/register" 
                  className="text-sm text-muted-foreground hover:underline"
                >
                  {t.register}
                </Link>
              </>
            )}
          </div>
        )}
      </div>
    </nav>
  );
}
