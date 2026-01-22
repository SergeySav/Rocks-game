# Forecast Insight - Product Requirements Document

## Original Problem Statement
Create a website for an information and analytical system based on prediction markets. The platform should feature interesting prediction markets, news, and analytical articles. Source prediction markets from polymarket.com, kalshi.com, opinion.trade, manifold.markets, and futuur.com.

## What's Been Implemented (as of Jan 22, 2026)

### Core Features ✅
- Full-stack React + FastAPI + MongoDB application
- Market aggregation from 5 providers with **correct URL formats**:
  - Polymarket: `https://polymarket.com/event/{event_slug}` (FIXED - uses EVENT slug, not market slug)
  - Kalshi: `https://kalshi.com/events/{event_ticker}`
  - Opinion.trade: `https://app.opinion.trade/market/{marketId}`
  - Manifold: `https://manifold.markets/{creator}/{slug}`
  - Futuur: `https://futuur.com/markets/{slug}`
- AI-powered news import and analytical articles
- User authentication with JWT
- Comments system
- Multi-language UI (EN, RU, FR, ES, ZH, HI)

### Admin Panel ✅ (NEW - Jan 22, 2026)
- **Manual Market Management** - new tab in admin panel:
  - Add markets manually with provider, title (EN/RU), URL, YES price, status
  - Delete markets
  - Toggle "Featured" status to control homepage display
  - View all markets with featured status indicators
- API endpoints:
  - `POST /api/admin/markets` - create market
  - `DELETE /api/admin/markets/{id}` - delete market
  - `POST /api/admin/markets/{id}/feature` - toggle featured status
  - `GET /api/admin/markets/list` - list all markets for admin

### UI/UX ✅
- **JetBrains Mono** font (modern monospace)
- **Homepage layout**: Name → Analytics (central) → 4 Trending Markets → News → Compact Status
- **Compact provider status**: Small badges with counts
- **4 trending markets** on homepage (most interesting/liquid, with featured markets prioritized)
- **Markets page**: Flat grid without column headers
- SEO: robots.txt, sitemap.xml, meta tags

### Auto-Update System ✅
- **Daily cron job** endpoint: `/api/cron/daily-update`
- Refreshes TOP-18 markets per provider
- Generates 1 analytical article with humor
- Imports 1 news item
- All content auto-translated to 6 languages

### Content ✅
- 14+ analytical articles including:
  - "How to Trade Prediction Markets: A Beginner's Guide"
  - "Weekly Top Markets to Watch"
  - "Market Analysis with Humor and Irony"
  - Cross-platform comparisons
  - Risk management guides

## Languages Supported
- English (EN) - default
- Russian (RU) - Cyrillic
- French (FR)
- Spanish (ES)
- Chinese (ZH) - Simplified
- Hindi (HI) - Devanagari हिंदी

## Key API Endpoints
- `GET /api/home/featured-markets?limit=4&lang=XX` - 4 trending markets (prioritizes is_featured=true)
- `GET /api/markets?provider=X&lang=XX` - Markets by provider
- `GET /api/providers/status` - Provider status with counts
- `POST /api/cron/daily-update?secret=XXX` - Daily auto-update

## Cron Setup
To run daily updates, set up cron:
```bash
# Run daily at 6 AM UTC
0 6 * * * curl -s -X POST "https://your-domain.com/api/cron/daily-update?secret=daily-update-2026"
```

## Admin Credentials
- Email: savinkinsergey@gmail.com
- Password: Fm$9kL2xQwerty#2026

## Backlog / Future Tasks

### P1 - Reddit-Based Analytics Articles
Rewrite analytics based on top 10 Reddit articles about prediction markets:
- Max 3000 characters
- Include source link
- Positive humor with light irony

### P1 - Comment Translation
Translate user comments to viewer's selected language

### P2 - Code Refactoring
Break down monolithic files:
- `server.py` → `routers/`, `services/`, `models/`
- `App.js` → `pages/`, `components/`

### P3 - Enhanced Features
- Real-time market price updates
- Market comparison tools
- User favorites/watchlist
- Historical price charts
- **Тренды изменения цен за 24 часа** - показывать стрелки ↑↓ и процент изменения цены рынков прямо в списке на главной странице
