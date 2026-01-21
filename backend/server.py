from fastapi import FastAPI, APIRouter, Depends, HTTPException, Header
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Literal, Any, Dict
import uuid
from datetime import datetime, timezone, timedelta

import jwt
from passlib.context import CryptContext
import requests
from bs4 import BeautifulSoup
import re


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

# MongoDB connection
mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

# App
app = FastAPI()
api_router = APIRouter(prefix="/api")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# -----------------------------
# Helpers
# -----------------------------

def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def get_or_create_setting(key: str, default_value: str) -> str:
    existing = await db.settings.find_one({"key": key}, {"_id": 0})
    if existing and "value" in existing:
        return str(existing["value"])
    await db.settings.insert_one(
        {
            "key": key,
            "value": default_value,
            "created_at": to_iso(now_utc()),
            "updated_at": to_iso(now_utc()),
        }
    )
    return default_value


async def get_jwt_secret() -> str:
    # Persisted secret (no need to edit .env)
    return await get_or_create_setting("jwt_secret", str(uuid.uuid4()))


def create_access_token(*, subject: str, secret: str, expires_minutes: int = 60 * 24 * 14) -> str:
    expire = now_utc() + timedelta(minutes=expires_minutes)
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, secret, algorithm="HS256")


async def get_current_user(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.replace("Bearer ", "", 1).strip()

    secret = await get_jwt_secret()
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


async def require_admin(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin required")
    return user


def safe_text(s: Optional[str], max_len: int = 4000) -> Optional[str]:
    if s is None:
        return None
    s2 = str(s)
    if len(s2) > max_len:
        return s2[: max_len - 3] + "..."
    return s2


# -----------------------------
# Models
# -----------------------------


class HealthResponse(BaseModel):
    ok: bool
    timestamp: datetime


class AuthRegisterIn(BaseModel):
    email: str
    password: str
    display_name: str


class AuthLoginIn(BaseModel):
    email: str
    password: str


class AuthTokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserPublic(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    email: str
    display_name: str
    is_admin: bool


Provider = Literal["polymarket", "kalshi", "opinion"]


class MarketOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    provider: Provider
    title: str
    url: str
    slug: Optional[str] = None
    external_id: Optional[str] = None
    category: Optional[str] = None
    yes_price: Optional[float] = None
    no_price: Optional[float] = None
    volume_24h: Optional[float] = None
    liquidity: Optional[float] = None
    status: str
    fetched_at: datetime


class NewsIn(BaseModel):
    title_ru: str
    title_en: str
    summary_ru: Optional[str] = ""
    summary_en: Optional[str] = ""
    body_ru: str
    body_en: str
    source_url: Optional[str] = ""
    tags: List[str] = []
    published_at: Optional[datetime] = None


class NewsOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    title_ru: str
    title_en: str
    summary_ru: str
    summary_en: str
    body_ru: str
    body_en: str
    source_url: str
    tags: List[str]
    published_at: datetime
    created_at: datetime
    updated_at: datetime


class ArticleIn(BaseModel):
    title_ru: str
    title_en: str
    excerpt_ru: Optional[str] = ""
    excerpt_en: Optional[str] = ""
    body_ru: str
    body_en: str
    tags: List[str] = []
    published_at: Optional[datetime] = None


class ArticleOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    title_ru: str
    title_en: str
    excerpt_ru: str
    excerpt_en: str
    body_ru: str
    body_en: str
    tags: List[str]
    published_at: datetime
    created_at: datetime
    updated_at: datetime


EntityType = Literal["market", "news", "article"]


class CommentIn(BaseModel):
    entity_type: EntityType
    entity_id: str
    text: str


class CommentOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    entity_type: EntityType
    entity_id: str
    user_id: str
    user_display_name: str
    text: str
    created_at: datetime


class ProvidersStatus(BaseModel):
    polymarket: str
    kalshi: str
    opinion: str


# -----------------------------
# Seed
# -----------------------------


async def ensure_indexes() -> None:
    await db.users.create_index("email", unique=True)
    await db.markets.create_index([("provider", 1), ("external_id", 1)], unique=True, sparse=True)
    await db.comments.create_index([("entity_type", 1), ("entity_id", 1), ("created_at", -1)])
    await db.news.create_index([("published_at", -1)])
    await db.articles.create_index([("published_at", -1)])


async def seed_content_if_empty() -> None:
    news_count = await db.news.count_documents({})
    if news_count == 0:
        now = now_utc()
        await db.news.insert_one(
            {
                "id": str(uuid.uuid4()),
                "title_ru": "Запуск MVP: аналитика рынков предсказаний",
                "title_en": "MVP launch: prediction markets analytics",
                "summary_ru": "Мы собрали первые рынки из Polymarket и подготовили инфраструктуру для Kalshi/Opinion.",
                "summary_en": "We pulled the first markets from Polymarket and prepared connectors for Kalshi/Opinion.",
                "body_ru": "## Что внутри\n\n- Рынки (агрегатор)\n- Новости\n- Аналитика\n- Комментарии\n\nСледующий шаг — расширить импорт и добавить токены для источников.",
                "body_en": "## What's inside\n\n- Markets (aggregator)\n- News\n- Analytics\n- Comments\n\nNext step: broaden import and add tokens for providers.",
                "source_url": "",
                "tags": ["mvp", "platform"],
                "published_at": to_iso(now),
                "created_at": to_iso(now),
                "updated_at": to_iso(now),
            }
        )

    art_count = await db.articles.count_documents({})
    if art_count == 0:
        now = now_utc()
        await db.articles.insert_one(
            {
                "id": str(uuid.uuid4()),
                "title_ru": "Как читать рынки предсказаний: краткий гайд",
                "title_en": "How to read prediction markets: a short guide",
                "excerpt_ru": "Разбираем цены, объёмы и вероятность — без лишней математики.",
                "excerpt_en": "Prices, volume, implied probability — without heavy math.",
                "body_ru": "### 1) Цена как вероятность\n\nЦена YES ~ вероятность (упрощённо).\n\n### 2) Объём и ликвидность\n\nСмотрите на глубину и спред — это важнее, чем «громкий заголовок».\n\n### 3) Риски\n\nРынки могут быть неликвидны и подвержены манипуляциям.",
                "body_en": "### 1) Price as probability\n\nYES price ~ probability (roughly).\n\n### 2) Volume & liquidity\n\nDepth and spread matter more than headlines.\n\n### 3) Risks\n\nMarkets can be illiquid and manipulable.",
                "tags": ["education", "markets"],
                "published_at": to_iso(now),
                "created_at": to_iso(now),
                "updated_at": to_iso(now),
            }
        )


@app.on_event("startup")
async def startup_event():
    await ensure_indexes()
    await seed_content_if_empty()


# -----------------------------
# Importers
# -----------------------------


def _requests_get(url: str, *, timeout: int = 20, headers: Optional[Dict[str, str]] = None) -> requests.Response:
    h = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122 Safari/537.36",
        "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
    }
    if headers:
        h.update(headers)
    resp = requests.get(url, timeout=timeout, headers=h)
    return resp


def fetch_polymarket_markets(limit: int = 30) -> List[Dict[str, Any]]:
    # Gamma API (public)
    url = f"https://gamma-api.polymarket.com/markets?limit={limit}&offset=0"
    resp = _requests_get(url, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    markets: List[Dict[str, Any]] = []
    for m in data:
        title = m.get("question") or m.get("title") or "(untitled)"
        slug = m.get("slug")
        market_url = m.get("url")
        if not market_url and slug:
            market_url = f"https://polymarket.com/market/{slug}"
        market = {
            "provider": "polymarket",
            "external_id": str(m.get("id") or m.get("conditionId") or slug or ""),
            "title": safe_text(title, 260) or "(untitled)",
            "slug": slug,
            "url": market_url or "https://polymarket.com",
            "category": safe_text(m.get("category"), 80),
            "yes_price": _to_float(m.get("outcomePrices", [None, None])[0] if isinstance(m.get("outcomePrices"), list) else m.get("yesPrice")),
            "no_price": _to_float(m.get("outcomePrices", [None, None])[1] if isinstance(m.get("outcomePrices"), list) else m.get("noPrice")),
            "volume_24h": _to_float(m.get("volume24hr") or m.get("volume24h")),
            "liquidity": _to_float(m.get("liquidity")),
            "status": "active" if m.get("active") else ("closed" if m.get("closed") else "unknown"),
            "raw": m,
        }
        markets.append(market)
    return markets


def _to_float(v: Any) -> Optional[float]:
    if v is None:
        return None
    try:
        return float(v)
    except Exception:
        return None


def parse_kalshi_markets(limit: int = 15) -> List[Dict[str, Any]]:
    # Fallback parser: public website HTML.
    # If Kalshi blocks or changes, we return empty list.
    url = "https://kalshi.com/markets"
    resp = _requests_get(url, timeout=20)
    if resp.status_code != 200:
        return []

    soup = BeautifulSoup(resp.text, "lxml")
    # Try to extract titles/links from anchors containing '/markets/'
    anchors = soup.select('a[href*="/markets/"]')
    seen = set()
    out: List[Dict[str, Any]] = []
    for a in anchors:
        href = a.get("href")
        if not href:
            continue
        if href in seen:
            continue
        seen.add(href)
        text = " ".join(a.get_text(" ").split())
        if not text or len(text) < 8:
            continue
        full_url = href if href.startswith("http") else f"https://kalshi.com{href}"
        external_id = href.strip("/").split("/")[-1]
        out.append(
            {
                "provider": "kalshi",
                "external_id": external_id,
                "title": safe_text(text, 260) or "(untitled)",
                "slug": external_id,
                "url": full_url,
                "category": None,
                "yes_price": None,
                "no_price": None,
                "volume_24h": None,
                "liquidity": None,
                "status": "unknown",
                "raw": {"href": href, "text": text},
            }
        )
        if len(out) >= limit:
            break
    return out


def parse_opinion_markets(limit: int = 15) -> List[Dict[str, Any]]:
    # Fallback parser: public website.
    url = "https://opinion.trade/markets"
    resp = _requests_get(url, timeout=20)
    if resp.status_code != 200:
        return []

    # Heuristic: look for market cards with links
    soup = BeautifulSoup(resp.text, "lxml")
    anchors = soup.select('a[href*="/market/"]')
    seen = set()
    out: List[Dict[str, Any]] = []
    for a in anchors:
        href = a.get("href")
        if not href:
            continue
        if href in seen:
            continue
        seen.add(href)
        text = " ".join(a.get_text(" ").split())
        if not text or len(text) < 8:
            continue
        full_url = href if href.startswith("http") else f"https://opinion.trade{href}"
        external_id = href.strip("/").split("/")[-1]
        out.append(
            {
                "provider": "opinion",
                "external_id": external_id,
                "title": safe_text(text, 260) or "(untitled)",
                "slug": external_id,
                "url": full_url,
                "category": None,
                "yes_price": None,
                "no_price": None,
                "volume_24h": None,
                "liquidity": None,
                "status": "unknown",
                "raw": {"href": href, "text": text},
            }
        )
        if len(out) >= limit:
            break
    return out


async def upsert_markets(markets: List[Dict[str, Any]]) -> int:
    updated = 0
    fetched = now_utc()
    for m in markets:
        provider = m.get("provider")
        external_id = m.get("external_id")
        if not provider or not external_id:
            continue

        doc = {
            "id": str(uuid.uuid4()),
            "provider": provider,
            "external_id": external_id,
            "title": m.get("title"),
            "slug": m.get("slug"),
            "url": m.get("url"),
            "category": m.get("category"),
            "yes_price": m.get("yes_price"),
            "no_price": m.get("no_price"),
            "volume_24h": m.get("volume_24h"),
            "liquidity": m.get("liquidity"),
            "status": m.get("status", "unknown"),
            "raw": m.get("raw"),
            "fetched_at": to_iso(fetched),
            "created_at": to_iso(now_utc()),
            "updated_at": to_iso(now_utc()),
        }

        existing = await db.markets.find_one({"provider": provider, "external_id": external_id}, {"_id": 0})
        if existing:
            doc["id"] = existing["id"]
            doc["created_at"] = existing.get("created_at", doc["created_at"])
            await db.markets.update_one(
                {"provider": provider, "external_id": external_id},
                {"$set": {**doc, "updated_at": to_iso(now_utc())}},
            )
            updated += 1
        else:
            await db.markets.insert_one(doc)
            updated += 1

    return updated


def provider_status_for(provider: str) -> str:
    if provider == "polymarket":
        return "ok"
    if provider == "kalshi":
        return "parsing_fallback (token later)"
    if provider == "opinion":
        return "parsing_fallback (api key later)"
    return "unknown"


# -----------------------------
# Routes
# -----------------------------


@api_router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(ok=True, timestamp=now_utc())


@api_router.get("/")
async def root():
    return {"message": "Forecast Insight API"}


# Auth
@api_router.post("/auth/register", response_model=UserPublic)
async def register(payload: AuthRegisterIn):
    email = payload.email.strip().lower()
    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="Invalid email")
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password too short")

    existing = await db.users.find_one({"email": email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    is_first = (await db.users.count_documents({})) == 0
    user = {
        "id": str(uuid.uuid4()),
        "email": email,
        "display_name": payload.display_name.strip()[:60],
        "password_hash": pwd_context.hash(payload.password),
        "is_admin": bool(is_first),
        "created_at": to_iso(now_utc()),
    }
    await db.users.insert_one(user)

    return UserPublic(
        id=user["id"],
        email=user["email"],
        display_name=user["display_name"],
        is_admin=user["is_admin"],
    )


@api_router.post("/auth/login", response_model=AuthTokenOut)
async def login(payload: AuthLoginIn):
    email = payload.email.strip().lower()
    user = await db.users.find_one({"email": email}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not pwd_context.verify(payload.password, user.get("password_hash")):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    secret = await get_jwt_secret()
    token = create_access_token(subject=user["id"], secret=secret)
    return AuthTokenOut(access_token=token)


@api_router.get("/auth/me", response_model=UserPublic)
async def me(user: Dict[str, Any] = Depends(get_current_user)):
    return UserPublic(
        id=user["id"],
        email=user["email"],
        display_name=user["display_name"],
        is_admin=user.get("is_admin", False),
    )


# Providers
@api_router.get("/providers/status", response_model=ProvidersStatus)
async def providers_status():
    return ProvidersStatus(
        polymarket=provider_status_for("polymarket"),
        kalshi=provider_status_for("kalshi"),
        opinion=provider_status_for("opinion"),
    )


# Markets
@api_router.get("/markets", response_model=List[MarketOut])
async def list_markets(
    provider: Optional[Provider] = None,
    q: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
):
    query: Dict[str, Any] = {}
    if provider:
        query["provider"] = provider
    if q:
        query["title"] = {"$regex": re.escape(q), "$options": "i"}

    cursor = db.markets.find(query, {"_id": 0}).sort([("fetched_at", -1)]).skip(offset).limit(min(limit, 100))
    items = await cursor.to_list(length=min(limit, 100))

    # ISO -> datetime
    for it in items:
        for k in ("fetched_at",):
            if isinstance(it.get(k), str):
                it[k] = datetime.fromisoformat(it[k])

    return [
        MarketOut(
            id=it["id"],
            provider=it["provider"],
            title=it.get("title") or "(untitled)",
            url=it.get("url") or "",
            slug=it.get("slug"),
            external_id=it.get("external_id"),
            category=it.get("category"),
            yes_price=it.get("yes_price"),
            no_price=it.get("no_price"),
            volume_24h=it.get("volume_24h"),
            liquidity=it.get("liquidity"),
            status=it.get("status", "unknown"),
            fetched_at=it.get("fetched_at") if isinstance(it.get("fetched_at"), datetime) else datetime.fromisoformat(it.get("fetched_at")),
        )
        for it in items
    ]


@api_router.get("/markets/{market_id}")
async def get_market(market_id: str):
    m = await db.markets.find_one({"id": market_id}, {"_id": 0})
    if not m:
        raise HTTPException(status_code=404, detail="Market not found")
    if isinstance(m.get("fetched_at"), str):
        m["fetched_at"] = datetime.fromisoformat(m["fetched_at"])
    return m


class RefreshIn(BaseModel):
    provider: Optional[Provider] = None


@api_router.post("/markets/refresh")
async def refresh_markets(payload: RefreshIn, _: Dict[str, Any] = Depends(require_admin)):
    providers: List[str] = [payload.provider] if payload.provider else ["polymarket", "kalshi", "opinion"]
    total = 0
    errors: Dict[str, str] = {}

    for p in providers:
        try:
            if p == "polymarket":
                markets = fetch_polymarket_markets(limit=40)
            elif p == "kalshi":
                markets = parse_kalshi_markets(limit=25)
            elif p == "opinion":
                markets = parse_opinion_markets(limit=25)
            else:
                markets = []

            total += await upsert_markets(markets)
        except Exception as e:
            logger.exception("refresh_markets failed for provider=%s", p)
            errors[p] = str(e)

    return {"updated": total, "errors": errors}


# News
@api_router.get("/news", response_model=List[NewsOut])
async def list_news(limit: int = 50, offset: int = 0):
    cursor = db.news.find({}, {"_id": 0}).sort([("published_at", -1)]).skip(offset).limit(min(limit, 100))
    items = await cursor.to_list(length=min(limit, 100))
    return [_coerce_news_out(x) for x in items]


@api_router.get("/news/{news_id}", response_model=NewsOut)
async def get_news(news_id: str):
    doc = await db.news.find_one({"id": news_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Not found")
    return _coerce_news_out(doc)


@api_router.post("/news", response_model=NewsOut)
async def create_news(payload: NewsIn, _: Dict[str, Any] = Depends(require_admin)):
    now = now_utc()
    doc = payload.model_dump()
    doc.update(
        {
            "id": str(uuid.uuid4()),
            "published_at": to_iso(payload.published_at or now),
            "created_at": to_iso(now),
            "updated_at": to_iso(now),
        }
    )
    await db.news.insert_one(doc)
    return _coerce_news_out(doc)


@api_router.put("/news/{news_id}", response_model=NewsOut)
async def update_news(news_id: str, payload: NewsIn, _: Dict[str, Any] = Depends(require_admin)):
    existing = await db.news.find_one({"id": news_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Not found")
    now = now_utc()
    doc = payload.model_dump()
    doc.update({"updated_at": to_iso(now), "published_at": to_iso(payload.published_at or datetime.fromisoformat(existing["published_at"]))})
    await db.news.update_one({"id": news_id}, {"$set": doc})
    updated = await db.news.find_one({"id": news_id}, {"_id": 0})
    return _coerce_news_out(updated)


@api_router.delete("/news/{news_id}")
async def delete_news(news_id: str, _: Dict[str, Any] = Depends(require_admin)):
    await db.news.delete_one({"id": news_id})
    return {"ok": True}


# Articles
@api_router.get("/articles", response_model=List[ArticleOut])
async def list_articles(limit: int = 50, offset: int = 0):
    cursor = db.articles.find({}, {"_id": 0}).sort([("published_at", -1)]).skip(offset).limit(min(limit, 100))
    items = await cursor.to_list(length=min(limit, 100))
    return [_coerce_article_out(x) for x in items]


@api_router.get("/articles/{article_id}", response_model=ArticleOut)
async def get_article(article_id: str):
    doc = await db.articles.find_one({"id": article_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Not found")
    return _coerce_article_out(doc)


@api_router.post("/articles", response_model=ArticleOut)
async def create_article(payload: ArticleIn, _: Dict[str, Any] = Depends(require_admin)):
    now = now_utc()
    doc = payload.model_dump()
    doc.update(
        {
            "id": str(uuid.uuid4()),
            "published_at": to_iso(payload.published_at or now),
            "created_at": to_iso(now),
            "updated_at": to_iso(now),
        }
    )
    await db.articles.insert_one(doc)
    return _coerce_article_out(doc)


@api_router.put("/articles/{article_id}", response_model=ArticleOut)
async def update_article(article_id: str, payload: ArticleIn, _: Dict[str, Any] = Depends(require_admin)):
    existing = await db.articles.find_one({"id": article_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Not found")
    now = now_utc()
    doc = payload.model_dump()
    doc.update(
        {
            "updated_at": to_iso(now),
            "published_at": to_iso(payload.published_at or datetime.fromisoformat(existing["published_at"])),
        }
    )
    await db.articles.update_one({"id": article_id}, {"$set": doc})
    updated = await db.articles.find_one({"id": article_id}, {"_id": 0})
    return _coerce_article_out(updated)


@api_router.delete("/articles/{article_id}")
async def delete_article(article_id: str, _: Dict[str, Any] = Depends(require_admin)):
    await db.articles.delete_one({"id": article_id})
    return {"ok": True}


# Comments
@api_router.get("/comments", response_model=List[CommentOut])
async def list_comments(entity_type: EntityType, entity_id: str):
    cursor = (
        db.comments.find({"entity_type": entity_type, "entity_id": entity_id}, {"_id": 0})
        .sort([("created_at", -1)])
        .limit(200)
    )
    items = await cursor.to_list(length=200)
    out: List[CommentOut] = []
    for it in items:
        if isinstance(it.get("created_at"), str):
            it["created_at"] = datetime.fromisoformat(it["created_at"])
        out.append(
            CommentOut(
                id=it["id"],
                entity_type=it["entity_type"],
                entity_id=it["entity_id"],
                user_id=it["user_id"],
                user_display_name=it.get("user_display_name") or "User",
                text=it.get("text") or "",
                created_at=it["created_at"],
            )
        )
    return out


@api_router.post("/comments", response_model=CommentOut)
async def create_comment(payload: CommentIn, user: Dict[str, Any] = Depends(get_current_user)):
    if not payload.text or len(payload.text.strip()) < 2:
        raise HTTPException(status_code=400, detail="Comment too short")
    now = now_utc()
    doc = {
        "id": str(uuid.uuid4()),
        "entity_type": payload.entity_type,
        "entity_id": payload.entity_id,
        "user_id": user["id"],
        "user_display_name": user.get("display_name") or "User",
        "text": payload.text.strip()[:2000],
        "created_at": to_iso(now),
    }
    await db.comments.insert_one(doc)
    return CommentOut(
        id=doc["id"],
        entity_type=doc["entity_type"],
        entity_id=doc["entity_id"],
        user_id=doc["user_id"],
        user_display_name=doc["user_display_name"],
        text=doc["text"],
        created_at=now,
    )


# -----------------------------
# Coercers
# -----------------------------


def _coerce_news_out(doc: Dict[str, Any]) -> NewsOut:
    def _dt(v: Any) -> datetime:
        if isinstance(v, datetime):
            return v
        if isinstance(v, str):
            return datetime.fromisoformat(v)
        return now_utc()

    return NewsOut(
        id=doc["id"],
        title_ru=doc.get("title_ru") or "",
        title_en=doc.get("title_en") or "",
        summary_ru=doc.get("summary_ru") or "",
        summary_en=doc.get("summary_en") or "",
        body_ru=doc.get("body_ru") or "",
        body_en=doc.get("body_en") or "",
        source_url=doc.get("source_url") or "",
        tags=doc.get("tags") or [],
        published_at=_dt(doc.get("published_at")),
        created_at=_dt(doc.get("created_at")),
        updated_at=_dt(doc.get("updated_at")),
    )


def _coerce_article_out(doc: Dict[str, Any]) -> ArticleOut:
    def _dt(v: Any) -> datetime:
        if isinstance(v, datetime):
            return v
        if isinstance(v, str):
            return datetime.fromisoformat(v)
        return now_utc()

    return ArticleOut(
        id=doc["id"],
        title_ru=doc.get("title_ru") or "",
        title_en=doc.get("title_en") or "",
        excerpt_ru=doc.get("excerpt_ru") or "",
        excerpt_en=doc.get("excerpt_en") or "",
        body_ru=doc.get("body_ru") or "",
        body_en=doc.get("body_en") or "",
        tags=doc.get("tags") or [],
        published_at=_dt(doc.get("published_at")),
        created_at=_dt(doc.get("created_at")),
        updated_at=_dt(doc.get("updated_at")),
    )


# Include router
app.include_router(api_router)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
