# Forecast Insight - Product Requirements Document

## Original Problem Statement
Create a website for an information and analytical system based on prediction markets. The platform should feature interesting prediction markets, news, and analytical articles. Source prediction markets from polymarket.com, kalshi.com, opinion.trade, manifold.markets, and futuur.com.

## What's Been Implemented (as of Jan 2026)

### Core Features ✅
- Full-stack React + FastAPI + MongoDB application
- Market aggregation from 5 providers with **correct URL formats**:
  - Polymarket: `https://polymarket.com/event/{slug}`
  - Kalshi: `https://kalshi.com/events/{event_ticker}`
  - Opinion.trade: `https://app.opinion.trade/market/{marketId}`
  - Manifold: `https://manifold.markets/{creator}/{slug}`
  - Futuur: `https://futuur.com/markets/{slug}`
- AI-powered news import and analytical articles
- User authentication with JWT
- Comments system
- Multi-language UI (EN, RU, FR, ES, ZH, HI)

### UI/UX ✅
- **JetBrains Mono** font (modern monospace)
- **Homepage layout**: Name → Analytics (central) → 4 Trending Markets → News → Compact Status
- **Compact provider status**: Small badges with counts
- **4 trending markets** on homepage (most interesting/liquid)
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
- `GET /api/home/featured-markets?limit=4&lang=XX` - 4 trending markets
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
- Email: admin@example.com
- Password: admin123

## Backlog / Future Tasks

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
