# Forecast Insight - Product Requirements Document

## Original Problem Statement
Create a website for an information and analytical system based on prediction markets. The platform should feature interesting prediction markets, news, and analytical articles. Source prediction markets from polymarket.com, kalshi.com, opinion.trade, manifold.markets, and futuur.com.

## What's Been Implemented (as of Jan 22, 2026)

### Core Features ✅
- Full-stack React + FastAPI + MongoDB application
- Market aggregation from 5 providers with **correct URL formats**:
  - Polymarket: `https://polymarket.com/event/{event_slug}` (FIXED - uses EVENT slug)
  - Kalshi: `https://kalshi.com/events/{event_ticker}`
  - **Opinion.trade: `https://app.opinion.trade/detail?topicId={id}` (FIXED Jan 22)**
  - Manifold: `https://manifold.markets/{creator}/{slug}`
  - Futuur: `https://futuur.com/markets/{slug}`
- AI-powered news import and analytical articles
- User authentication with JWT
- Comments system
- Multi-language UI (EN, RU, FR, ES, ZH, HI)
- **All 310 markets now have Russian translations** (Jan 22)

### Admin Panel ✅
- **Manual Market Management** - tab in admin panel:
  - Add markets manually with provider, title (EN/RU), URL, YES price, status
  - Delete markets
  - Toggle "Featured" status to control homepage display
  - View all markets with featured status indicators

### Next.js SSR Migration ✅ (Completed Jan 22, 2026)
- Migrated from Create React App to **Next.js 16**
- **Server-Side Rendering (SSR)** for all pages - Google can now index all content
- Все страницы рендерятся на сервере с полным контентом в HTML
- **Market title translations** work correctly when switching languages
- Multi-language support: EN, RU, FR, ES, ZH, HI
- Features:
  - Homepage with analytics, markets, news, provider status
  - Markets list with filtering and search
  - Market detail pages with comments
  - News and Analytics pages
  - Login/Register
  - Admin panel with market management

### Comment Translation ✅ (Completed Jan 22, 2026)
- Comments are automatically translated to user's selected language
- Original text shown below in italics for reference
- Translations cached in database for performance
- Supports: RU, FR, ES, ZH, HI

### Daily Content Generation ✅ (Completed Jan 22, 2026)
- Endpoint `/api/cron/daily-update` generates fresh content
- Creates 1 analytical article with humor and market insights
- Imports 1 news item from GDELT
- Articles limited to 3000 characters per language
- Script: `/app/backend/run_daily_update.sh`

### UI/UX ✅
- **JetBrains Mono** font (modern monospace)
- **Homepage layout**: Name → Analytics (central) → 4 Trending Markets → News → Compact Status
- **4 trending markets** on homepage (featured markets prioritized)
- SEO: robots.txt, sitemap.xml, meta tags

## Languages Supported
- English (EN) - default
- Russian (RU) - Cyrillic
- French (FR)
- Spanish (ES)
- Chinese (ZH) - Simplified
- Hindi (HI) - Devanagari

## Admin Credentials
- Email: savinkinsergey@gmail.com
- Password: Fm$9kL2xQwerty#2026

## Backlog / Future Tasks

### P1 - Reddit-Based Analytics Articles
Rewrite analytics based on top 10 Reddit articles about prediction markets:
- Max 3000 characters
- Include source link
- Positive humor with light irony

### P1 - Daily Cron Job
Set up automated daily content updates

### P2 - Comment Translation
Translate user comments to viewer's selected language

### P2 - Code Refactoring
Break down monolithic backend file:
- `server.py` → `routers/`, `services/`, `models/`

### P3 - Enhanced Features
- Real-time market price updates
- Market comparison tools
- User favorites/watchlist
- Historical price charts
- **Тренды изменения цен за 24 часа** - показывать стрелки ↑↓ и процент изменения цены рынков прямо в списке на главной странице
