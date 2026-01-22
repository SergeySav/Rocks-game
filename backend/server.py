from fastapi import FastAPI, APIRouter, Depends, HTTPException, Header
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Literal, Any, Dict, Tuple
import uuid
from datetime import datetime, timezone, timedelta

import jwt
from passlib.context import CryptContext
import requests
from bs4 import BeautifulSoup
import re

from emergentintegrations.llm.chat import LlmChat, UserMessage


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


def from_iso(v: Any) -> datetime:
    if isinstance(v, datetime):
        return v
    if isinstance(v, str):
        return datetime.fromisoformat(v)
    return now_utc()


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


async def set_setting(key: str, value: str) -> None:
    await db.settings.update_one(
        {"key": key},
        {
            "$set": {
                "key": key,
                "value": value,
                "updated_at": to_iso(now_utc()),
            },
            "$setOnInsert": {"created_at": to_iso(now_utc())},
        },
        upsert=True,
    )


async def get_setting(key: str) -> Optional[str]:
    existing = await db.settings.find_one({"key": key}, {"_id": 0})
    if not existing:
        return None
    return str(existing.get("value")) if existing.get("value") is not None else None


async def get_jwt_secret() -> str:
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


def _to_float(v: Any) -> Optional[float]:
    if v is None:
        return None
    try:
        return float(v)
    except Exception:
        return None


def _requests_get(url: str, *, timeout: int = 25, headers: Optional[Dict[str, str]] = None) -> requests.Response:
    h = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122 Safari/537.36",
        "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
    }
    if headers:
        h.update(headers)
    return requests.get(url, timeout=timeout, headers=h)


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


Provider = Literal["polymarket", "kalshi", "opinion", "manifold", "futuur"]


class MarketOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    provider: Provider
    title: str
    title_en: Optional[str] = None
    title_ru: Optional[str] = None
    title_fr: Optional[str] = None
    title_es: Optional[str] = None
    title_zh: Optional[str] = None
    title_hi: Optional[str] = None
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
    is_featured: Optional[bool] = False


class MarketCreateIn(BaseModel):
    """Model for creating a market manually."""
    provider: Provider
    title: str
    title_ru: Optional[str] = None
    title_en: Optional[str] = None
    url: str
    yes_price: Optional[float] = None
    no_price: Optional[float] = None
    status: str = "active"
    is_featured: bool = False


class MarketUpdateIn(BaseModel):
    """Model for updating a market."""
    title: Optional[str] = None
    title_ru: Optional[str] = None
    title_en: Optional[str] = None
    url: Optional[str] = None
    yes_price: Optional[float] = None
    no_price: Optional[float] = None
    status: Optional[str] = None
    is_featured: Optional[bool] = None


class NewsIn(BaseModel):
    # RU/EN for manual admin authoring
    title_ru: str
    title_en: str
    summary_ru: Optional[str] = ""
    summary_en: Optional[str] = ""
    body_ru: str
    body_en: str
    # Optional extra languages (used by importer)
    title_fr: Optional[str] = ""
    title_es: Optional[str] = ""
    title_zh: Optional[str] = ""
    summary_fr: Optional[str] = ""
    summary_es: Optional[str] = ""
    summary_zh: Optional[str] = ""
    body_fr: Optional[str] = ""
    body_es: Optional[str] = ""
    body_zh: Optional[str] = ""

    source_url: Optional[str] = ""
    tags: List[str] = []
    published_at: Optional[datetime] = None


class NewsOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    title_ru: str
    title_en: str
    title_fr: str
    title_es: str
    title_zh: str

    summary_ru: str
    summary_en: str
    summary_fr: str
    summary_es: str
    summary_zh: str

    body_ru: str
    body_en: str
    body_fr: str
    body_es: str
    body_zh: str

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

    title_fr: Optional[str] = ""
    title_es: Optional[str] = ""
    title_zh: Optional[str] = ""
    excerpt_fr: Optional[str] = ""
    excerpt_es: Optional[str] = ""
    excerpt_zh: Optional[str] = ""
    body_fr: Optional[str] = ""
    body_es: Optional[str] = ""
    body_zh: Optional[str] = ""

    tags: List[str] = []
    published_at: Optional[datetime] = None


class ArticleOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    title_ru: str
    title_en: str
    title_fr: str
    title_es: str
    title_zh: str

    excerpt_ru: str
    excerpt_en: str
    excerpt_fr: str
    excerpt_es: str
    excerpt_zh: str

    body_ru: str
    body_en: str
    body_fr: str
    body_es: str
    body_zh: str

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
    text_translated: Optional[str] = None  # Translated text for viewer's language
    created_at: datetime


class ProviderStatusItem(BaseModel):
    status: str
    count: int


class ProvidersStatus(BaseModel):
    polymarket: ProviderStatusItem
    kalshi: ProviderStatusItem
    opinion: ProviderStatusItem
    manifold: ProviderStatusItem
    futuur: ProviderStatusItem


class ProviderKeysOut(BaseModel):
    opinion_apikey_set: bool
    futuur_token_set: bool


class ProviderKeysIn(BaseModel):
    opinion_apikey: Optional[str] = None
    futuur_token: Optional[str] = None


class ImportNewsIn(BaseModel):
    limit: int = 10


# -----------------------------
# Startup
# -----------------------------


async def ensure_indexes() -> None:
    await db.users.create_index("email", unique=True)
    await db.markets.create_index([("provider", 1), ("external_id", 1)], unique=True, sparse=True)
    await db.comments.create_index([("entity_type", 1), ("entity_id", 1), ("created_at", -1)])
    await db.news.create_index([("published_at", -1)])
    await db.articles.create_index([("published_at", -1)])
    # Unique only for non-empty URLs. Without partialFilterExpression, empty-string duplicates break unique index.
    # NOTE: Some Mongo deployments have limited partial index expression support.
    # For MVP we keep this as a non-unique index and dedupe at application level.
    await db.news.create_index("source_url")


async def seed_content_if_empty() -> None:
    # No default placeholder content. Content is added via admin import/generation.
    return


@app.on_event("startup")
async def startup_event():
    await ensure_indexes()
    await seed_content_if_empty()


# -----------------------------
# Provider connectors (markets)
# -----------------------------


def fetch_polymarket_markets(limit: int = 75, offset: int = 0) -> List[Dict[str, Any]]:
    """Fetch markets from Polymarket events API with correct URLs.
    
    IMPORTANT: Polymarket has two levels:
    - Event (parent): e.g. "Super Bowl Champion 2026" with slug "super-bowl-champion-2026-731"
    - Market (child): e.g. "Will the LA Rams win Super Bowl 2026?" with its own slug
    
    The correct URL format is always: https://polymarket.com/event/{EVENT_SLUG}
    NOT the individual market slug!
    """
    url = f"https://gamma-api.polymarket.com/events?closed=false&limit={limit}&offset={offset}"
    resp = _requests_get(url, timeout=25)
    resp.raise_for_status()
    events = resp.json()

    markets: List[Dict[str, Any]] = []
    for ev in events:
        # CRITICAL: Use the EVENT slug, not individual market slug
        event_slug = ev.get("slug")
        event_id = str(ev.get("id") or "")
        event_title = ev.get("title") or "(untitled)"
        
        # Correct Polymarket URL format using EVENT slug (not market slug)
        market_url = f"https://polymarket.com/event/{event_slug}" if event_slug else "https://polymarket.com"
        
        # Skip inactive events
        if not ev.get("active", True):
            continue
        
        # Get aggregated data from event level
        ev_markets = ev.get("markets") or []
        
        # Calculate total volume and liquidity at event level
        total_volume_24h = _to_float(ev.get("volume24hr"))
        total_liquidity = _to_float(ev.get("liquidity"))
        
        # For yes/no price, use the first active market's prices
        yes_price = None
        no_price = None
        
        for m in ev_markets:
            if m.get("active") and not m.get("closed"):
                outcome_prices = m.get("outcomePrices")
                if isinstance(outcome_prices, str):
                    try:
                        import json
                        outcome_prices = json.loads(outcome_prices)
                    except Exception:
                        outcome_prices = None
                
                if isinstance(outcome_prices, list) and len(outcome_prices) >= 2:
                    yes_price = _to_float(outcome_prices[0])
                    no_price = _to_float(outcome_prices[1])
                    break
        
        # If no active market found, try first market
        if yes_price is None and ev_markets:
            first_market = ev_markets[0]
            outcome_prices = first_market.get("outcomePrices")
            if isinstance(outcome_prices, str):
                try:
                    import json
                    outcome_prices = json.loads(outcome_prices)
                except Exception:
                    outcome_prices = None
            
            if isinstance(outcome_prices, list) and len(outcome_prices) >= 2:
                yes_price = _to_float(outcome_prices[0])
                no_price = _to_float(outcome_prices[1])

        # Create one market entry per EVENT (not per individual market)
        market = {
            "provider": "polymarket",
            "external_id": event_id,  # Use event ID as unique identifier
            "title": safe_text(event_title, 260) or "(untitled)",
            "slug": event_slug,  # EVENT slug for URL
            "url": market_url,
            "category": safe_text(ev.get("category"), 80),
            "yes_price": yes_price,
            "no_price": no_price,
            "volume_24h": total_volume_24h,
            "liquidity": total_liquidity,
            "status": "active" if ev.get("active") else ("closed" if ev.get("closed") else "unknown"),
            "raw": ev,
        }
        if market["external_id"]:
            markets.append(market)

    return markets


def fetch_kalshi_events(limit: int = 75) -> List[Dict[str, Any]]:
    url = f"https://api.elections.kalshi.com/trade-api/v2/events?limit={min(limit, 200)}&status=open"
    resp = _requests_get(url, timeout=25)
    resp.raise_for_status()
    data = resp.json()

    events = data.get("events") or []
    out: List[Dict[str, Any]] = []
    for ev in events:
        event_ticker = ev.get("event_ticker")
        title = ev.get("title") or "(untitled)"
        if not event_ticker:
            continue

        # Correct Kalshi URL format: https://kalshi.com/events/{event_ticker}
        market_url = f"https://kalshi.com/events/{event_ticker}"
        
        out.append(
            {
                "provider": "kalshi",
                "external_id": str(event_ticker),
                "title": safe_text(title, 260) or "(untitled)",
                "slug": str(event_ticker),
                "url": market_url,
                "category": safe_text(ev.get("category"), 80),
                "yes_price": 0.5,  # Default price for display (Kalshi events don't have single price)
                "no_price": 0.5,
                "volume_24h": None,
                "liquidity": None,
                "status": "open",
                "raw": ev,
            }
        )

    return out


async def get_opinion_apikey() -> Optional[str]:
    v = await get_setting("provider_opinion_apikey")
    if not v:
        return None
    v = v.strip()
    return v if v else None


def fetch_opinion_markets(limit: int = 20, page: int = 1, apikey: str = "") -> List[Dict[str, Any]]:
    url = f"https://openapi.opinion.trade/openapi/market?page={page}&limit={min(limit, 20)}"
    resp = _requests_get(url, timeout=25, headers={"apikey": apikey})
    resp.raise_for_status()
    data = resp.json()

    result = data.get("result") or {}
    items = result.get("list") or []

    out: List[Dict[str, Any]] = []
    for m in items:
        market_id = m.get("marketId")
        title = m.get("marketTitle") or "(untitled)"
        if market_id is None:
            continue
        
        # Correct Opinion.trade URL format: https://app.opinion.trade/detail?topicId={id}
        market_url = f"https://app.opinion.trade/detail?topicId={market_id}"
        status = m.get("statusEnum") or str(m.get("status") or "unknown")
        
        # Only include active markets
        if status.lower() not in ["activated", "active", "open"]:
            continue
        
        # Opinion API doesn't return prices in list endpoint
        # Use 0.5 as default for active markets
        yes_price = _to_float(m.get("yesPrice")) if m.get("yesPrice") else 0.5
        no_price = _to_float(m.get("noPrice")) if m.get("noPrice") else 0.5

        out.append(
            {
                "provider": "opinion",
                "external_id": str(market_id),
                "title": safe_text(title, 260) or "(untitled)",
                "slug": str(market_id),
                "url": market_url,
                "category": None,
                "yes_price": yes_price,
                "no_price": no_price,
                "volume_24h": _to_float(m.get("volume24h")),
                "liquidity": _to_float(m.get("liquidity")),
                "status": safe_text(status, 40) or "unknown",
                "raw": m,
            }
        )

    return out


async def upsert_markets(markets: List[Dict[str, Any]], translate: bool = False) -> int:
    updated = 0
    fetched = now_utc()
    
    # Collect titles for batch translation if needed
    titles_to_translate: List[Dict[str, Any]] = []
    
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
            "title_en": m.get("title"),  # Original is English
            "title_ru": None,
            "title_fr": None,
            "title_es": None,
            "title_zh": None,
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
            # Preserve existing translations if present
            doc["title_ru"] = existing.get("title_ru")
            doc["title_fr"] = existing.get("title_fr")
            doc["title_es"] = existing.get("title_es")
            doc["title_zh"] = existing.get("title_zh")
            await db.markets.update_one(
                {"provider": provider, "external_id": external_id},
                {"$set": {**doc, "updated_at": to_iso(now_utc())}},
            )
            updated += 1
        else:
            await db.markets.insert_one(doc)
            updated += 1
        
        # Queue for translation if no translations exist
        if translate and not existing:
            titles_to_translate.append({"id": doc["id"], "title": doc["title"]})
    
    # Batch translate titles if needed
    if translate and titles_to_translate:
        try:
            await translate_market_titles_batch(titles_to_translate)
        except Exception as e:
            logger.exception("Failed to translate market titles: %s", e)

    return updated


async def translate_market_titles_batch(items: List[Dict[str, str]]) -> None:
    """Translate market titles to RU/FR/ES/ZH in batch."""
    if not items:
        return
    
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        logger.warning("EMERGENT_LLM_KEY not set, skipping translation")
        return
    
    # Process in batches of 20
    batch_size = 20
    for i in range(0, len(items), batch_size):
        batch = items[i:i + batch_size]
        
        system = (
            "You are a translator for prediction market titles. "
            "Translate English titles to Russian (Cyrillic), French, Spanish, and Simplified Chinese. "
            "Keep translations concise and natural. Return STRICT JSON only."
        )
        
        payload = {
            "task": "Translate these prediction market titles to RU/FR/ES/ZH/HI",
            "titles": [{"id": it["id"], "en": it["title"]} for it in batch],
            "output_schema": {
                "translations": [
                    {"id": "same as input", "ru": "Russian (Cyrillic)", "fr": "French", "es": "Spanish", "zh": "Simplified Chinese", "hi": "Hindi (Devanagari)"}
                ]
            },
            "constraints": [
                "Return STRICT JSON only, no code fences",
                "translations array must have same length as input",
                "Keep each id exactly as provided",
                "Use Cyrillic for Russian",
                "Use Simplified Chinese characters for ZH",
                "Use Devanagari script for Hindi (HI)"
            ]
        }
        
        try:
            chat = (
                LlmChat(api_key=api_key, session_id=f"market-translate-{uuid.uuid4()}", system_message=system)
                .with_model("openai", "gpt-4o")
                .with_params(
                    response_format={"type": "json_object"},
                    temperature=0.1,
                    max_tokens=4000,
                    max_budget=2,
                )
            )
            
            resp = await chat.send_message(UserMessage(text=str(payload)))
            text = resp if isinstance(resp, str) else str(resp)
            
            import json
            try:
                data = json.loads(text)
            except Exception:
                m = re.search(r"\{.*\}", text, flags=re.S)
                if not m:
                    continue
                data = json.loads(m.group(0))
            
            translations = data.get("translations", [])
            for tr in translations:
                if not isinstance(tr, dict):
                    continue
                market_id = tr.get("id")
                if not market_id:
                    continue
                
                await db.markets.update_one(
                    {"id": market_id},
                    {"$set": {
                        "title_ru": safe_text(tr.get("ru"), 300),
                        "title_fr": safe_text(tr.get("fr"), 300),
                        "title_es": safe_text(tr.get("es"), 300),
                        "title_zh": safe_text(tr.get("zh"), 300),
                        "title_hi": safe_text(tr.get("hi"), 300),
                    }}
                )
        except Exception as e:
            logger.exception("Batch translation failed: %s", e)


async def compute_provider_status() -> ProvidersStatus:
    # Count only active markets with prices (what users actually see)
    active_filter = {
        "status": {"$in": ["active", "open", "Activated"]},
        "yes_price": {"$ne": None}
    }
    
    counts = {
        "polymarket": await db.markets.count_documents({"provider": "polymarket", **active_filter}),
        "kalshi": await db.markets.count_documents({"provider": "kalshi", **active_filter}),
        "opinion": await db.markets.count_documents({"provider": "opinion", "status": {"$in": ["active", "open", "Activated"]}}),
        "manifold": await db.markets.count_documents({"provider": "manifold", **active_filter}),
        "futuur": await db.markets.count_documents({"provider": "futuur", **active_filter}),
    }

    opinion_key = await get_opinion_apikey()
    futuur_token = await get_futuur_token()

    def status_for(provider: str) -> str:
        if counts[provider] > 0:
            return "ok"
        if provider == "opinion" and not opinion_key:
            return "needs_token"
        if provider == "futuur" and not futuur_token:
            return "needs_token"
        return "empty"

    return ProvidersStatus(
        polymarket=ProviderStatusItem(status=status_for("polymarket"), count=counts["polymarket"]),
        kalshi=ProviderStatusItem(status=status_for("kalshi"), count=counts["kalshi"]),
        opinion=ProviderStatusItem(status=status_for("opinion"), count=counts["opinion"]),
        manifold=ProviderStatusItem(status=status_for("manifold"), count=counts["manifold"]),
        futuur=ProviderStatusItem(status=status_for("futuur"), count=counts["futuur"]),
    )


def fetch_manifold_markets(limit: int = 50) -> List[Dict[str, Any]]:
    url = f"https://api.manifold.markets/v0/markets?limit={min(limit, 100)}"
    resp = _requests_get(url, timeout=25)
    resp.raise_for_status()
    data = resp.json()

    out: List[Dict[str, Any]] = []
    for m in data:
        mid = m.get("id")
        question = m.get("question") or m.get("text") or "(untitled)"
        url_m = m.get("url") or (f"https://manifold.markets/{m.get('creatorUsername','')}/{m.get('slug','')}" if m.get("slug") else "https://manifold.markets")
        prob = _to_float(m.get("probability"))
        status = "closed" if m.get("isResolved") else ("active" if not m.get("closeTime") else "active")

        out.append(
            {
                "provider": "manifold",
                "external_id": str(mid) if mid is not None else "",
                "title": safe_text(question, 260) or "(untitled)",
                "slug": safe_text(m.get("slug"), 120),
                "url": url_m,
                "category": safe_text(m.get("groupSlugs", [None])[0] if isinstance(m.get("groupSlugs"), list) and m.get("groupSlugs") else None, 80),
                "yes_price": prob,
                "no_price": (1 - prob) if prob is not None else None,
                "volume_24h": None,
                "liquidity": None,
                "status": status,
                "raw": m,
            }
        )

    return [x for x in out if x.get("external_id")]


async def get_futuur_token() -> Optional[str]:
    v = await get_setting("provider_futuur_token")
    if not v:
        return None
    v = v.strip()
    return v if v else None


def fetch_futuur_markets(limit: int = 50, offset: int = 0, token: str = "") -> List[Dict[str, Any]]:
    # Futuur API requires trailing slash and auth header
    url = f"https://api.futuur.com/api/v1/markets/?limit={min(limit, 100)}&offset={max(offset, 0)}"
    resp = _requests_get(
        url,
        timeout=25,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0",
        },
    )
    resp.raise_for_status()
    data = resp.json()
    results = data.get("results") or []

    out: List[Dict[str, Any]] = []
    for m in results:
        mid = m.get("id")
        title = m.get("title") or "(untitled)"
        slug = m.get("slug")
        url_guess = f"https://futuur.com/markets/{slug}" if slug else "https://futuur.com"
        status = m.get("status_display") or m.get("status") or "unknown"

        # Try to infer a yes price for binary markets if present
        yes_price = None
        no_price = None
        if m.get("is_binary") is True and isinstance(m.get("outcomes"), list) and m.get("outcomes"):
            # pick first outcome price if present
            p = m["outcomes"][0].get("price") if isinstance(m["outcomes"][0], dict) else None
            if isinstance(p, dict):
                # use canonical currency if present
                cur = m.get("canonical_currency") or "USDC"
                yes_price = _to_float(p.get(cur) or p.get("USDC"))
                if yes_price is not None:
                    no_price = 1 - yes_price

        out.append(
            {
                "provider": "futuur",
                "external_id": str(mid) if mid is not None else "",
                "title": safe_text(title, 260) or "(untitled)",
                "slug": safe_text(slug, 120),
                "url": url_guess,
                "category": safe_text((m.get("category") or {}).get("title") if isinstance(m.get("category"), dict) else None, 80),
                "yes_price": yes_price,
                "no_price": no_price,
                "volume_24h": None,
                "liquidity": _to_float(m.get("volume_real_money")),
                "status": safe_text(status, 40) or "unknown",
                "raw": m,
            }
        )

    return [x for x in out if x.get("external_id")]


# -----------------------------
# News import: GDELT + AI summary/translation
# -----------------------------


def gdelt_fetch_candidates(limit: int = 25) -> List[Dict[str, Any]]:
    # Rolling 3 months via start/end
    now = datetime.utcnow()
    start = now - timedelta(days=90)

    query = '(Polymarket OR Kalshi OR "prediction market" OR "event contracts") (CFTC OR regulation OR volume OR sports OR election OR crypto)'

    params = {
        "query": query,
        "mode": "ArtList",
        "format": "json",
        "startdatetime": start.strftime("%Y%m%d%H%M%S"),
        "enddatetime": now.strftime("%Y%m%d%H%M%S"),
        "maxrecords": str(min(limit, 250)),
        "sort": "HybridRel",
    }

    url = "https://api.gdeltproject.org/api/v2/doc/doc"
    resp = requests.get(url, params=params, timeout=25)
    resp.raise_for_status()
    data = resp.json()
    return data.get("articles") or []


def extract_article_evidence(url: str) -> Dict[str, str]:
    # We don't store copyrighted full text.
    # We only use minimal evidence (title, meta description, small excerpt) to generate a paraphrased summary.
    try:
        r = _requests_get(url, timeout=20)
        if r.status_code != 200:
            return {"meta": "", "excerpt": ""}
        soup = BeautifulSoup(r.text, "lxml")

        meta_desc = ""
        md = soup.find("meta", attrs={"name": "description"})
        if md and md.get("content"):
            meta_desc = " ".join(md.get("content").split())

        # Try <article> first
        container = soup.find("article") or soup.body
        paras: List[str] = []
        if container:
            for p in container.find_all("p"):
                txt = " ".join(p.get_text(" ").split())
                if txt and len(txt) > 40:
                    paras.append(txt)
                if len("\n".join(paras)) > 2500:
                    break

        excerpt = "\n".join(paras)
        excerpt = safe_text(excerpt, 2800) or ""

        # If no article paragraphs, fallback to meta only
        return {"meta": safe_text(meta_desc, 600) or "", "excerpt": excerpt}
    except Exception:
        return {"meta": "", "excerpt": ""}


async def llm_translate_missing(news_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Translate EN fields into RU/FR/ES/ZH.

    Returns a list with the same order and same length as input.
    """
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="LLM key not configured")

    system = (
        "You are a professional translator for a fintech news digest. "
        "Translate EN to RU (Russian, Cyrillic), FR (French), ES (Spanish), ZH (Simplified Chinese). "
        "Return STRICT JSON only."
    )

    payload = {
        "task": "Translate EN fields for each item into RU/FR/ES/ZH.",
        "items": [
            {
                "source_url": it.get("source_url"),
                "title_en": it.get("title_en"),
                "summary_en": it.get("summary_en"),
                "body_en": it.get("body_en"),
            }
            for it in news_items
        ],
        "output_schema": {
            "news": [
                {
                    "source_url": "same as input",
                    "title_ru": "Russian (Cyrillic)",
                    "title_fr": "French",
                    "title_es": "Spanish",
                    "title_zh": "Simplified Chinese",
                    "summary_ru": "Russian (Cyrillic)",
                    "summary_fr": "French",
                    "summary_es": "Spanish",
                    "summary_zh": "Simplified Chinese",
                    "body_ru": "Russian markdown",
                    "body_fr": "French markdown",
                    "body_es": "Spanish markdown",
                    "body_zh": "Simplified Chinese markdown",
                }
            ]
        },
        "constraints": [
            "Return STRICT JSON only. No code fences.",
            "Key must be exactly 'news'.",
            "news array length MUST equal input length.",
            "Each output item must keep the same source_url.",
            "Use Cyrillic characters for Russian fields.",
            "Use Simplified Chinese characters for ZH fields.",
            "Do not add any facts, only translate.",
            "Keep it concise."
        ],
    }

    chat = (
        LlmChat(api_key=api_key, session_id=f"news-translate-{uuid.uuid4()}", system_message=system)
        .with_model("openai", "gpt-4o")
        .with_params(
            response_format={"type": "json_object"},
            temperature=0.1,
            max_tokens=5200,
            max_budget=3,
        )
    )

    resp = await chat.send_message(UserMessage(text=str(payload)))
    text = resp if isinstance(resp, str) else str(resp)

    import json

    try:
        data = json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, flags=re.S)
        if not m:
            raise HTTPException(status_code=500, detail="LLM returned non-JSON")
        data = json.loads(m.group(0))

    out = data.get("news")
    if not isinstance(out, list):
        raise HTTPException(status_code=500, detail="LLM schema mismatch")

    if len(out) != len(news_items):
        raise HTTPException(status_code=500, detail="LLM returned wrong length")

    cleaned: List[Dict[str, Any]] = []
    for it in out:
        if not isinstance(it, dict):
            cleaned.append({})
            continue
        cleaned.append(it)

    return cleaned


def _looks_cyrillic(s: str) -> bool:
    return bool(re.search(r"[\u0400-\u04FF]", s or ""))


def _looks_cjk(s: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", s or ""))


def _is_missing_translation(lang: str, val: str, en: str) -> bool:
    v = (val or "").strip()
    e = (en or "").strip()
    if not v:
        return True

    # If identical to EN, treat as missing
    if e and v == e:
        return True

    if lang == "ru" and not _looks_cyrillic(v):
        return True

    if lang == "zh" and not _looks_cjk(v):
        return True

    # For FR/ES a simple heuristic: if fully ASCII and identical-ish to EN, it's likely not translated.
    if lang in ("fr", "es"):
        if e and v.lower() == e.lower():
            return True

    return False


async def llm_build_news_bundle(items: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    """One-call LLM: takes a list of evidence objects and returns translated summaries.

    This reduces cost vs 10 separate calls.
    """
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="LLM key not configured")

    system = (
        "You are an editor for a multilingual news digest about prediction markets. "
        "You must ONLY use the provided evidence. Never invent facts. "
        "Do not quote long verbatim passages. Paraphrase in your own words. "
        "Return STRICT JSON only."
    )

    prompt = {
        "task": "Create a multilingual digest of news items about prediction markets.",
        "items": items,
        "output": {
            "news": "array of objects with these fields: source_url, title_ru/en/fr/es/zh, summary_ru/en/fr/es/zh, body_ru/en/fr/es/zh, tags"
        },
        "constraints": [
            "Return STRICT JSON only. No markdown fences.",
            "news must be an array with the SAME length as input items.",
            "Each item must keep the same source_url as provided.",
            "No more than ~380 words per language per item.",
            "Use neutral tone.",
            "Each body must end with a bullet list of 3-5 key takeaways.",
        ],
    }

    # Use a cheaper default model for bulk translation/summarization
    chat = (
        LlmChat(api_key=api_key, session_id=f"news-bundle-{uuid.uuid4()}", system_message=system)
        .with_model("openai", "gpt-4o")
        .with_params(
            response_format={"type": "json_object"},
            temperature=0.2,
            max_tokens=4200,
            max_budget=3,
        )
    )

    resp = await chat.send_message(UserMessage(text=str(prompt)))
    text = resp if isinstance(resp, str) else str(resp)

    import json

    try:
        data = json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, flags=re.S)
        if not m:
            raise HTTPException(status_code=500, detail="LLM returned non-JSON")
        data = json.loads(m.group(0))

    news = data.get("news")
    if not isinstance(news, list):
        raise HTTPException(status_code=500, detail="LLM schema mismatch")

    cleaned: List[Dict[str, Any]] = []
    for idx, it in enumerate(news):
        if not isinstance(it, dict):
            continue

        # sanitize
        for k in [
            "source_url",
            "title_ru",
            "title_en",
            "title_fr",
            "title_es",
            "title_zh",
            "summary_ru",
            "summary_en",
            "summary_fr",
            "summary_es",
            "summary_zh",
            "body_ru",
            "body_en",
            "body_fr",
            "body_es",
            "body_zh",
        ]:
            it[k] = safe_text(it.get(k, ""), 12000) or ""

        # Fallbacks if the model left something blank
        fallback_title = safe_text(items[idx].get("title", ""), 260) or ""
        it["title_en"] = it.get("title_en") or fallback_title
        it["summary_en"] = it.get("summary_en") or ""
        it["body_en"] = it.get("body_en") or ""

        # Keep placeholder translations for now; we will repair missing ones in a second pass.
        it["title_ru"] = it.get("title_ru") or it["title_en"]
        it["title_fr"] = it.get("title_fr") or it["title_en"]
        it["title_es"] = it.get("title_es") or it["title_en"]
        it["title_zh"] = it.get("title_zh") or it["title_en"]

        it["summary_ru"] = it.get("summary_ru") or it["summary_en"]
        it["summary_fr"] = it.get("summary_fr") or it["summary_en"]
        it["summary_es"] = it.get("summary_es") or it["summary_en"]
        it["summary_zh"] = it.get("summary_zh") or it["summary_en"]

        it["body_ru"] = it.get("body_ru") or it["body_en"]
        it["body_fr"] = it.get("body_fr") or it["body_en"]
        it["body_es"] = it.get("body_es") or it["body_en"]
        it["body_zh"] = it.get("body_zh") or it["body_en"]

        tags = it.get("tags")
        if not isinstance(tags, list):
            tags = []
        it["tags"] = [safe_text(x, 40) for x in tags if x]

        cleaned.append(it)

    # Second pass: fix missing translations (RU/ZH often left in EN)
    to_fix: List[int] = []
    for i, it in enumerate(cleaned):
        en_title = it.get("title_en", "")
        en_summary = it.get("summary_en", "")
        en_body = it.get("body_en", "")

        checks = [
            ("ru", it.get("title_ru", ""), en_title),
            ("fr", it.get("title_fr", ""), en_title),
            ("es", it.get("title_es", ""), en_title),
            ("zh", it.get("title_zh", ""), en_title),
            ("ru", it.get("summary_ru", ""), en_summary),
            ("fr", it.get("summary_fr", ""), en_summary),
            ("es", it.get("summary_es", ""), en_summary),
            ("zh", it.get("summary_zh", ""), en_summary),
            ("ru", it.get("body_ru", ""), en_body),
            ("fr", it.get("body_fr", ""), en_body),
            ("es", it.get("body_es", ""), en_body),
            ("zh", it.get("body_zh", ""), en_body),
        ]

        if any(_is_missing_translation(lang, val, en) for (lang, val, en) in checks):
            to_fix.append(i)

    if to_fix:
        subset = [
            {
                "source_url": cleaned[i].get("source_url"),
                "title_en": cleaned[i].get("title_en"),
                "summary_en": cleaned[i].get("summary_en"),
                "body_en": cleaned[i].get("body_en"),
            }
            for i in to_fix
        ]
        try:
            fixed = await llm_translate_missing(subset)
            # Apply
            for j, idx in enumerate(to_fix):
                f = fixed[j] if j < len(fixed) else {}
                if isinstance(f, dict):
                    cleaned[idx]["title_ru"] = safe_text(f.get("title_ru") or cleaned[idx]["title_ru"], 12000) or cleaned[idx]["title_ru"]
                    cleaned[idx]["title_fr"] = safe_text(f.get("title_fr") or cleaned[idx]["title_fr"], 12000) or cleaned[idx]["title_fr"]
                    cleaned[idx]["title_es"] = safe_text(f.get("title_es") or cleaned[idx]["title_es"], 12000) or cleaned[idx]["title_es"]
                    cleaned[idx]["title_zh"] = safe_text(f.get("title_zh") or cleaned[idx]["title_zh"], 12000) or cleaned[idx]["title_zh"]
                    cleaned[idx]["summary_ru"] = safe_text(f.get("summary_ru") or cleaned[idx]["summary_ru"], 12000) or cleaned[idx]["summary_ru"]
                    cleaned[idx]["summary_fr"] = safe_text(f.get("summary_fr") or cleaned[idx]["summary_fr"], 12000) or cleaned[idx]["summary_fr"]
                    cleaned[idx]["summary_es"] = safe_text(f.get("summary_es") or cleaned[idx]["summary_es"], 12000) or cleaned[idx]["summary_es"]
                    cleaned[idx]["summary_zh"] = safe_text(f.get("summary_zh") or cleaned[idx]["summary_zh"], 12000) or cleaned[idx]["summary_zh"]
                    cleaned[idx]["body_ru"] = safe_text(f.get("body_ru") or cleaned[idx]["body_ru"], 12000) or cleaned[idx]["body_ru"]
                    cleaned[idx]["body_fr"] = safe_text(f.get("body_fr") or cleaned[idx]["body_fr"], 12000) or cleaned[idx]["body_fr"]
                    cleaned[idx]["body_es"] = safe_text(f.get("body_es") or cleaned[idx]["body_es"], 12000) or cleaned[idx]["body_es"]
                    cleaned[idx]["body_zh"] = safe_text(f.get("body_zh") or cleaned[idx]["body_zh"], 12000) or cleaned[idx]["body_zh"]
        except Exception:
            logger.exception("news translation repair failed")

    return cleaned


async def import_news(limit: int = 10) -> Tuple[int, List[Dict[str, str]]]:
    candidates = gdelt_fetch_candidates(limit=60)

    errors: List[Dict[str, str]] = []

    # Prepare evidence list (avoid duplicates, avoid already imported)
    prepared: List[Dict[str, str]] = []
    seen = set()

    for art in candidates:
        if len(prepared) >= limit:
            break

        url = art.get("url")
        title = art.get("title") or ""
        if not url or not title:
            continue

        # Skip if already in DB
        exists = await db.news.find_one({"source_url": url}, {"_id": 0, "id": 1})
        if exists:
            continue

        key = f"{art.get('domain','')}::{title[:140]}"
        if key in seen:
            continue
        seen.add(key)

        evidence = extract_article_evidence(url)
        prepared.append(
            {
                "source_url": url,
                "title": safe_text(title, 300) or "",
                "publisher": safe_text(art.get("domain") or art.get("sourceCountry") or "", 80) or "",
                "seen_date": safe_text(art.get("seendate") or "", 40) or "",
                "meta_description": evidence.get("meta", ""),
                "excerpt": evidence.get("excerpt", ""),
            }
        )

    if not prepared:
        return 0, errors

    # One-call LLM to generate multilingual items
    try:
        items = await llm_build_news_bundle(prepared)
    except Exception as e:
        logger.exception("news import failed")
        return 0, [{"error": str(e)}]

    imported = 0
    for i, art in enumerate(items):
        url = art.get("source_url") or prepared[i].get("source_url")
        if not url:
            continue

        now = now_utc()
        doc = {
            "id": str(uuid.uuid4()),
            "title_ru": art.get("title_ru", ""),
            "title_en": art.get("title_en", ""),
            "title_fr": art.get("title_fr", ""),
            "title_es": art.get("title_es", ""),
            "title_zh": art.get("title_zh", ""),
            "summary_ru": art.get("summary_ru", ""),
            "summary_en": art.get("summary_en", ""),
            "summary_fr": art.get("summary_fr", ""),
            "summary_es": art.get("summary_es", ""),
            "summary_zh": art.get("summary_zh", ""),
            "body_ru": art.get("body_ru", ""),
            "body_en": art.get("body_en", ""),
            "body_fr": art.get("body_fr", ""),
            "body_es": art.get("body_es", ""),
            "body_zh": art.get("body_zh", ""),
            "source_url": url,
            "tags": art.get("tags", []),
            "published_at": prepared[i].get("seen_date") or to_iso(now),
            "created_at": to_iso(now),
            "updated_at": to_iso(now),
        }

        try:
            await db.news.insert_one(doc)
            imported += 1
        except Exception as e:
            errors.append({"url": url, "error": str(e)})

    return imported, errors


async def llm_generate_analytics_articles(stats: Dict[str, Any]) -> List[Dict[str, Any]]:
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="LLM key not configured")

    system = (
        "You are a multilingual analyst for prediction markets. "
        "Write original analytical articles (not copied), using the provided platform stats and general principles. "
        "Avoid fabricating precise claims; if unsure, state assumptions. Return STRICT JSON only."
    )

    prompt = {
        "task": "Generate 4 analytical articles about prediction markets and cross-platform comparison.",
        "platform_stats": stats,
        "output_schema": {
            "articles": [
                {
                    "title_ru": "",
                    "title_en": "",
                    "title_fr": "",
                    "title_es": "",
                    "title_zh": "",
                    "excerpt_ru": "",
                    "excerpt_en": "",
                    "excerpt_fr": "",
                    "excerpt_es": "",
                    "excerpt_zh": "",
                    "body_ru": "markdown",
                    "body_en": "markdown",
                    "body_fr": "markdown",
                    "body_es": "markdown",
                    "body_zh": "markdown",
                    "tags": [""],
                }
            ]
        },
        "constraints": [
            "Exactly 4 articles.",
            "Each article: 900-1400 words per language max.",
            "Include at least one small comparison table in markdown in EN version (others can be translated).",
            "Topics to cover: (1) how to read odds/price, (2) liquidity/volume/spread, (3) cross-platform discrepancies & arbitrage, (4) regulation & trust."
        ],
    }

    chat = (
        LlmChat(api_key=api_key, session_id=f"analytics-{uuid.uuid4()}", system_message=system)
        .with_model("openai", "gpt-4o")
        .with_params(
            response_format={"type": "json_object"},
            temperature=0.3,
            max_tokens=6000,
            max_budget=8,
        )
    )

    resp = await chat.send_message(UserMessage(text=str(prompt)))
    text = resp if isinstance(resp, str) else str(resp)

    import json

    try:
        data = json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, flags=re.S)
        if not m:
            raise HTTPException(status_code=500, detail="LLM returned non-JSON")
        data = json.loads(m.group(0))

    arts = data.get("articles")
    if not isinstance(arts, list):
        raise HTTPException(status_code=500, detail="LLM schema mismatch")

    cleaned = []
    for a in arts[:4]:
        if not isinstance(a, dict):
            continue
        cleaned.append(a)
    return cleaned


async def build_platform_stats() -> Dict[str, Any]:
    total = await db.markets.count_documents({})
    by_provider = {}
    for p in ["polymarket", "kalshi", "opinion", "manifold", "futuur"]:
        by_provider[p] = await db.markets.count_documents({"provider": p})

    priced_polymarket = await db.markets.count_documents({"provider": "polymarket", "yes_price": {"$ne": None}})

    # Recent sample titles to guide analysis
    sample = await db.markets.find({}, {"_id": 0, "provider": 1, "title": 1}).limit(12).to_list(12)

    return {
        "total_markets_cached": total,
        "markets_by_provider": by_provider,
        "polymarket_markets_with_prices": priced_polymarket,
        "sample_market_titles": sample,
        "notes": "Kalshi endpoint used is events; it may not include per-market prices in this MVP. Opinion OpenAPI list endpoint used; price fields may require token endpoints.",
    }


async def llm_generate_real_analytics(stats: Dict[str, Any], top_markets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Generate 5 in-depth analytical articles based on real market data."""
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="LLM key not configured")

    system = (
        "You are an expert financial analyst specializing in prediction markets. "
        "Write 5 comprehensive analytical articles using the provided real market data. "
        "Each article should be professional, data-driven, and useful for traders and researchers. "
        "Include specific market examples and probabilities from the data. "
        "Write in all 5 languages: English, Russian, French, Spanish, Chinese. "
        "Return STRICT JSON only."
    )

    prompt = {
        "task": "Generate 5 high-quality analytical articles about prediction markets using this real data",
        "platform_stats": stats,
        "top_markets_by_liquidity": top_markets,
        "article_topics": [
            "1. Market Overview: Analysis of current top prediction markets across all platforms, highlighting most liquid and active markets",
            "2. Cross-Platform Comparison: Detailed comparison of Polymarket, Kalshi, Opinion.trade, Manifold, and Futuur - fees, liquidity, market types",
            "3. Arbitrage Opportunities: How to identify and exploit price differences between platforms, with real examples",
            "4. Risk Management: Understanding prediction market risks, position sizing, and portfolio diversification strategies",
            "5. Market Making & Liquidity: How market makers work, understanding spreads, and evaluating market depth"
        ],
        "output_schema": {
            "articles": [
                {
                    "title_en": "English title",
                    "title_ru": "Russian title (Cyrillic)",
                    "title_fr": "French title",
                    "title_es": "Spanish title",
                    "title_zh": "Chinese title (Simplified)",
                    "excerpt_en": "English excerpt (2-3 sentences)",
                    "excerpt_ru": "Russian excerpt",
                    "excerpt_fr": "French excerpt",
                    "excerpt_es": "Spanish excerpt",
                    "excerpt_zh": "Chinese excerpt",
                    "body_en": "Full article in English (markdown, 800-1200 words)",
                    "body_ru": "Full article in Russian (markdown)",
                    "body_fr": "Full article in French (markdown)",
                    "body_es": "Full article in Spanish (markdown)",
                    "body_zh": "Full article in Chinese (markdown)",
                    "tags": ["tag1", "tag2"]
                }
            ]
        },
        "constraints": [
            "Return STRICT JSON only, no code fences",
            "Exactly 5 articles",
            "Use real market data and probabilities from the provided data",
            "Include markdown tables where appropriate",
            "Each article 800-1200 words",
            "Professional tone suitable for traders and analysts",
            "Use Cyrillic for Russian, Simplified Chinese for ZH"
        ]
    }

    chat = (
        LlmChat(api_key=api_key, session_id=f"real-analytics-{uuid.uuid4()}", system_message=system)
        .with_model("openai", "gpt-4o")
        .with_params(
            response_format={"type": "json_object"},
            temperature=0.3,
            max_tokens=12000,
            max_budget=15,
        )
    )

    resp = await chat.send_message(UserMessage(text=str(prompt)))
    text = resp if isinstance(resp, str) else str(resp)

    import json

    try:
        data = json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, flags=re.S)
        if not m:
            raise HTTPException(status_code=500, detail="LLM returned non-JSON")
        data = json.loads(m.group(0))

    arts = data.get("articles")
    if not isinstance(arts, list):
        raise HTTPException(status_code=500, detail="LLM schema mismatch")

    cleaned = []
    for a in arts[:5]:
        if not isinstance(a, dict):
            continue
        cleaned.append(a)
    return cleaned


# -----------------------------
# Routes
# -----------------------------


@api_router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(ok=True, timestamp=now_utc())


@api_router.get("/home/featured-markets")
async def get_featured_markets(limit: int = 12, lang: str = "en"):
    """Return featured markets first, then interleaved mix of markets from ALL providers."""
    
    # First, get manually featured markets
    featured_cursor = db.markets.find(
        {"is_featured": True, "yes_price": {"$ne": None}},
        {"_id": 0}
    ).sort([("updated_at", -1)]).limit(limit)
    featured_markets = await featured_cursor.to_list(length=limit)
    
    result: List[Dict[str, Any]] = list(featured_markets)
    featured_ids = {m["id"] for m in featured_markets}
    
    # If we need more markets, get from ALL providers and interleave
    remaining = limit - len(result)
    if remaining > 0:
        providers_list = ["polymarket", "kalshi", "opinion", "manifold", "futuur"]
        
        # Get top markets from each provider
        provider_markets = {}
        for provider in providers_list:
            query = {
                "provider": provider,
                "status": {"$in": ["active", "open", "Activated"]},
                "yes_price": {"$ne": None},
                "id": {"$nin": list(featured_ids)},
            }
            cursor = (
                db.markets.find(query, {"_id": 0})
                .sort([("liquidity", -1), ("volume_24h", -1)])
                .limit(5)  # Get top 5 from each provider
            )
            items = await cursor.to_list(length=5)
            provider_markets[provider] = items
        
        # Interleave markets from different providers (round-robin)
        interleaved = []
        max_rounds = 5
        for round_idx in range(max_rounds):
            for provider in providers_list:
                if round_idx < len(provider_markets.get(provider, [])):
                    market = provider_markets[provider][round_idx]
                    if market["id"] not in featured_ids:
                        interleaved.append(market)
                        if len(interleaved) >= remaining:
                            break
            if len(interleaved) >= remaining:
                break
        
        result.extend(interleaved[:remaining])
    
    # Convert fetched_at to datetime if string
    for it in result:
        if isinstance(it.get("fetched_at"), str):
            it["fetched_at"] = datetime.fromisoformat(it["fetched_at"])
    
    return [
        MarketOut(
            id=it["id"],
            provider=it["provider"],
            title=_get_localized_title(it, lang),
            title_en=it.get("title_en") or it.get("title"),
            title_ru=it.get("title_ru"),
            title_fr=it.get("title_fr"),
            title_es=it.get("title_es"),
            title_zh=it.get("title_zh"),
            title_hi=it.get("title_hi"),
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
            is_featured=it.get("is_featured", False),
        )
        for it in result
    ]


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
    return await compute_provider_status()


@api_router.get("/admin/provider-keys", response_model=ProviderKeysOut)
async def provider_keys(_: Dict[str, Any] = Depends(require_admin)):
    return ProviderKeysOut(
        opinion_apikey_set=bool(await get_opinion_apikey()),
        futuur_token_set=bool(await get_futuur_token()),
    )


@api_router.put("/admin/provider-keys", response_model=ProviderKeysOut)
async def update_provider_keys(payload: ProviderKeysIn, _: Dict[str, Any] = Depends(require_admin)):
    if payload.opinion_apikey is not None:
        val = payload.opinion_apikey.strip()
        await set_setting("provider_opinion_apikey", val)

    if payload.futuur_token is not None:
        val = payload.futuur_token.strip()
        await set_setting("provider_futuur_token", val)

    return ProviderKeysOut(
        opinion_apikey_set=bool(await get_opinion_apikey()),
        futuur_token_set=bool(await get_futuur_token()),
    )


# Markets
@api_router.get("/markets", response_model=List[MarketOut])
async def list_markets(
    provider: Optional[Provider] = None,
    q: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    lang: str = "en",
    interleave: bool = True,  # Interleave providers when no specific provider selected
):
    # Filter: only active/open markets with price
    query: Dict[str, Any] = {
        "status": {"$in": ["active", "open", "Activated"]},
        "yes_price": {"$ne": None},
    }
    if provider:
        query["provider"] = provider
    if q:
        query["$or"] = [
            {"title": {"$regex": re.escape(q), "$options": "i"}},
            {"title_en": {"$regex": re.escape(q), "$options": "i"}},
            {"title_ru": {"$regex": re.escape(q), "$options": "i"}},
        ]

    # If no provider specified and interleave=True, get interleaved results
    if not provider and interleave and not q:
        providers_list = ["polymarket", "kalshi", "opinion", "manifold", "futuur"]
        provider_markets = {}
        
        for prov in providers_list:
            prov_query = {**query, "provider": prov}
            cursor = (
                db.markets.find(prov_query, {"_id": 0})
                .sort([("liquidity", -1), ("volume_24h", -1)])
                .limit(limit)
            )
            provider_markets[prov] = await cursor.to_list(length=limit)
        
        # Interleave markets (round-robin across providers)
        items = []
        max_rounds = limit
        for round_idx in range(max_rounds):
            for prov in providers_list:
                if round_idx < len(provider_markets.get(prov, [])):
                    items.append(provider_markets[prov][round_idx])
                    if len(items) >= limit:
                        break
            if len(items) >= limit:
                break
        
        # Apply offset
        items = items[offset:offset + limit]
    else:
        # Sort by liquidity and volume descending (trending/popular first)
        cursor = (
            db.markets.find(query, {"_id": 0})
            .sort([("liquidity", -1), ("volume_24h", -1), ("fetched_at", -1)])
            .skip(offset)
            .limit(min(limit, 100))
        )
        items = await cursor.to_list(length=min(limit, 100))

    for it in items:
        if isinstance(it.get("fetched_at"), str):
            it["fetched_at"] = datetime.fromisoformat(it["fetched_at"])

    return [
        MarketOut(
            id=it["id"],
            provider=it["provider"],
            title=_get_localized_title(it, lang),
            title_en=it.get("title_en") or it.get("title"),
            title_ru=it.get("title_ru"),
            title_fr=it.get("title_fr"),
            title_es=it.get("title_es"),
            title_zh=it.get("title_zh"),
            title_hi=it.get("title_hi"),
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


def _get_localized_title(market: Dict[str, Any], lang: str) -> str:
    """Get market title in requested language, fallback to English."""
    if lang == "ru" and market.get("title_ru"):
        return market["title_ru"]
    if lang == "fr" and market.get("title_fr"):
        return market["title_fr"]
    if lang == "es" and market.get("title_es"):
        return market["title_es"]
    if lang == "zh" and market.get("title_zh"):
        return market["title_zh"]
    if lang == "hi" and market.get("title_hi"):
        return market["title_hi"]
    return market.get("title_en") or market.get("title") or "(untitled)"


@api_router.get("/markets/{market_id}")
async def get_market(market_id: str, lang: str = "en"):
    m = await db.markets.find_one({"id": market_id}, {"_id": 0})
    if not m:
        raise HTTPException(status_code=404, detail="Market not found")
    if isinstance(m.get("fetched_at"), str):
        m["fetched_at"] = datetime.fromisoformat(m["fetched_at"])
    
    # Add localized title
    m["title"] = _get_localized_title(m, lang)
    return m


@api_router.get("/markets/{market_id}/comments", response_model=List[CommentOut])
async def get_market_comments(market_id: str, lang: str = "en"):
    """Get comments for a specific market with optional translation."""
    cursor = (
        db.comments.find({"entity_type": "market", "entity_id": market_id}, {"_id": 0})
        .sort([("created_at", -1)])
        .limit(200)
    )
    items = await cursor.to_list(length=200)
    out: List[CommentOut] = []
    
    # Translate comments if language is not English
    translate_lang = lang if lang in ["ru", "fr", "es", "zh", "hi"] else None
    
    for it in items:
        text_translated = None
        if translate_lang:
            # Check if we have cached translation
            translations_cache = it.get("translations", {})
            if translate_lang in translations_cache:
                text_translated = translations_cache[translate_lang]
            else:
                # Translate and cache
                text_translated = await translate_comment(it.get("text", ""), translate_lang)
                if text_translated:
                    await db.comments.update_one(
                        {"id": it["id"]},
                        {"$set": {f"translations.{translate_lang}": text_translated}}
                    )
        
        out.append(
            CommentOut(
                id=it["id"],
                entity_type=it["entity_type"],
                entity_id=it["entity_id"],
                user_id=it["user_id"],
                user_display_name=it.get("user_display_name") or "User",
                text=it.get("text") or "",
                text_translated=text_translated,
                created_at=from_iso(it.get("created_at")),
            )
        )
    return out


# Admin: Market Management
@api_router.post("/admin/markets")
async def admin_create_market(payload: MarketCreateIn, _: Dict[str, Any] = Depends(require_admin)):
    """Create a new market manually."""
    now = now_utc()
    doc = {
        "id": str(uuid.uuid4()),
        "provider": payload.provider,
        "external_id": f"manual-{uuid.uuid4().hex[:8]}",
        "title": payload.title,
        "title_en": payload.title_en or payload.title,
        "title_ru": payload.title_ru,
        "title_fr": None,
        "title_es": None,
        "title_zh": None,
        "title_hi": None,
        "slug": None,
        "url": payload.url,
        "category": None,
        "yes_price": payload.yes_price,
        "no_price": payload.no_price,
        "volume_24h": None,
        "liquidity": None,
        "status": payload.status,
        "is_featured": payload.is_featured,
        "is_manual": True,
        "fetched_at": to_iso(now),
        "created_at": to_iso(now),
        "updated_at": to_iso(now),
    }
    await db.markets.insert_one(doc)
    return {"id": doc["id"], "message": "Market created"}


@api_router.put("/admin/markets/{market_id}")
async def admin_update_market(market_id: str, payload: MarketUpdateIn, _: Dict[str, Any] = Depends(require_admin)):
    """Update a market."""
    update_fields = {}
    if payload.title is not None:
        update_fields["title"] = payload.title
        update_fields["title_en"] = payload.title
    if payload.title_ru is not None:
        update_fields["title_ru"] = payload.title_ru
    if payload.title_en is not None:
        update_fields["title_en"] = payload.title_en
    if payload.url is not None:
        update_fields["url"] = payload.url
    if payload.yes_price is not None:
        update_fields["yes_price"] = payload.yes_price
    if payload.no_price is not None:
        update_fields["no_price"] = payload.no_price
    if payload.status is not None:
        update_fields["status"] = payload.status
    if payload.is_featured is not None:
        update_fields["is_featured"] = payload.is_featured
    
    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    update_fields["updated_at"] = to_iso(now_utc())
    
    result = await db.markets.update_one({"id": market_id}, {"$set": update_fields})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Market not found")
    
    return {"message": "Market updated"}


@api_router.delete("/admin/markets/{market_id}")
async def admin_delete_market(market_id: str, _: Dict[str, Any] = Depends(require_admin)):
    """Delete a market."""
    result = await db.markets.delete_one({"id": market_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Market not found")
    return {"message": "Market deleted"}


@api_router.post("/admin/markets/{market_id}/feature")
async def admin_toggle_featured(market_id: str, _: Dict[str, Any] = Depends(require_admin)):
    """Toggle featured status of a market."""
    market = await db.markets.find_one({"id": market_id}, {"_id": 0, "is_featured": 1})
    if not market:
        raise HTTPException(status_code=404, detail="Market not found")
    
    new_featured = not market.get("is_featured", False)
    await db.markets.update_one({"id": market_id}, {"$set": {"is_featured": new_featured}})
    
    return {"is_featured": new_featured}


@api_router.get("/admin/markets/list")
async def admin_list_markets(
    _: Dict[str, Any] = Depends(require_admin),
    provider: Optional[str] = None,
    featured_only: bool = False,
    limit: int = 100,
):
    """List markets for admin management."""
    query: Dict[str, Any] = {}
    if provider:
        query["provider"] = provider
    if featured_only:
        query["is_featured"] = True
    
    cursor = db.markets.find(query, {"_id": 0}).sort([("is_featured", -1), ("created_at", -1)]).limit(limit)
    items = await cursor.to_list(length=limit)
    return items


class RefreshIn(BaseModel):
    provider: Optional[Provider] = None
    translate: bool = True  # Enable translation by default


@api_router.post("/markets/refresh")
async def refresh_markets(payload: RefreshIn, _: Dict[str, Any] = Depends(require_admin)):
    providers: List[str] = [payload.provider] if payload.provider else ["polymarket", "kalshi", "opinion", "manifold", "futuur"]
    total = 0
    errors: Dict[str, str] = {}

    opinion_key = await get_opinion_apikey()

    for p in providers:
        try:
            if p == "polymarket":
                markets = fetch_polymarket_markets(limit=75, offset=0)
            elif p == "kalshi":
                markets = fetch_kalshi_events(limit=75)
            elif p == "opinion":
                if not opinion_key:
                    raise Exception("Opinion apikey not set. Set it in Admin → Provider keys.")
                markets = fetch_opinion_markets(limit=20, page=1, apikey=opinion_key)
            elif p == "manifold":
                markets = fetch_manifold_markets(limit=50)
            elif p == "futuur":
                futuur_token = await get_futuur_token()
                if not futuur_token:
                    raise Exception("Futuur token not set. Set it in Admin → Provider keys.")
                markets = fetch_futuur_markets(limit=50, offset=0, token=futuur_token)
            else:
                markets = []

            total += await upsert_markets(markets, translate=payload.translate)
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

    # Ensure all languages present (fallback to EN)
    for lang in ["fr", "es", "zh"]:
        doc[f"title_{lang}"] = doc.get(f"title_{lang}") or doc.get("title_en")
        doc[f"summary_{lang}"] = doc.get(f"summary_{lang}") or doc.get("summary_en")
        doc[f"body_{lang}"] = doc.get(f"body_{lang}") or doc.get("body_en")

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

    for lang in ["fr", "es", "zh"]:
        doc[f"title_{lang}"] = doc.get(f"title_{lang}") or doc.get("title_en")
        doc[f"summary_{lang}"] = doc.get(f"summary_{lang}") or doc.get("summary_en")
        doc[f"body_{lang}"] = doc.get(f"body_{lang}") or doc.get("body_en")

    doc.update(
        {
            "updated_at": to_iso(now),
            "published_at": to_iso(payload.published_at or from_iso(existing.get("published_at"))),
        }
    )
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

    for lang in ["fr", "es", "zh"]:
        doc[f"title_{lang}"] = doc.get(f"title_{lang}") or doc.get("title_en")
        doc[f"excerpt_{lang}"] = doc.get(f"excerpt_{lang}") or doc.get("excerpt_en")
        doc[f"body_{lang}"] = doc.get(f"body_{lang}") or doc.get("body_en")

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

    for lang in ["fr", "es", "zh"]:
        doc[f"title_{lang}"] = doc.get(f"title_{lang}") or doc.get("title_en")
        doc[f"excerpt_{lang}"] = doc.get(f"excerpt_{lang}") or doc.get("excerpt_en")
        doc[f"body_{lang}"] = doc.get(f"body_{lang}") or doc.get("body_en")

    doc.update(
        {
            "updated_at": to_iso(now),
            "published_at": to_iso(payload.published_at or from_iso(existing.get("published_at"))),
        }
    )
    await db.articles.update_one({"id": article_id}, {"$set": doc})
    updated = await db.articles.find_one({"id": article_id}, {"_id": 0})
    return _coerce_article_out(updated)


@api_router.delete("/articles/{article_id}")
async def delete_article(article_id: str, _: Dict[str, Any] = Depends(require_admin)):
    await db.articles.delete_one({"id": article_id})
    return {"ok": True}


# Admin: content generators
@api_router.post("/admin/news/import")
async def admin_import_news(payload: ImportNewsIn, _: Dict[str, Any] = Depends(require_admin)):
    limit = max(1, min(int(payload.limit or 10), 10))
    imported, errors = await import_news(limit=limit)
    return {"imported": imported, "errors": errors}


@api_router.post("/admin/markets/translate")
async def admin_translate_markets(_: Dict[str, Any] = Depends(require_admin)):
    """Translate all market titles that don't have translations yet."""
    # Find markets without translations
    cursor = db.markets.find(
        {"title_ru": None, "title": {"$ne": None}},
        {"_id": 0, "id": 1, "title": 1}
    ).limit(100)
    items = await cursor.to_list(length=100)
    
    if not items:
        return {"translated": 0, "message": "No markets need translation"}
    
    titles_to_translate = [{"id": it["id"], "title": it["title"]} for it in items]
    
    try:
        await translate_market_titles_batch(titles_to_translate)
        return {"translated": len(titles_to_translate)}
    except Exception as e:
        logger.exception("Translation failed: %s", e)
        return {"translated": 0, "error": str(e)}


@api_router.post("/admin/articles/generate")
async def admin_generate_articles(_: Dict[str, Any] = Depends(require_admin)):
    stats = await build_platform_stats()
    arts = await llm_generate_analytics_articles(stats)

    created = 0
    now = now_utc()
    for a in arts:
        doc = {
            "id": str(uuid.uuid4()),
            "title_ru": safe_text(a.get("title_ru", ""), 260) or "",
            "title_en": safe_text(a.get("title_en", ""), 260) or "",
            "title_fr": safe_text(a.get("title_fr", ""), 260) or "",
            "title_es": safe_text(a.get("title_es", ""), 260) or "",
            "title_zh": safe_text(a.get("title_zh", ""), 260) or "",
            "excerpt_ru": safe_text(a.get("excerpt_ru", ""), 500) or "",
            "excerpt_en": safe_text(a.get("excerpt_en", ""), 500) or "",
            "excerpt_fr": safe_text(a.get("excerpt_fr", ""), 500) or "",
            "excerpt_es": safe_text(a.get("excerpt_es", ""), 500) or "",
            "excerpt_zh": safe_text(a.get("excerpt_zh", ""), 500) or "",
            "body_ru": safe_text(a.get("body_ru", ""), 20000) or "",
            "body_en": safe_text(a.get("body_en", ""), 20000) or "",
            "body_fr": safe_text(a.get("body_fr", ""), 20000) or "",
            "body_es": safe_text(a.get("body_es", ""), 20000) or "",
            "body_zh": safe_text(a.get("body_zh", ""), 20000) or "",
            "tags": a.get("tags", []) if isinstance(a.get("tags"), list) else [],
            "published_at": to_iso(now),
            "created_at": to_iso(now),
            "updated_at": to_iso(now),
        }
        await db.articles.insert_one(doc)
        created += 1

    return {"created": created}


@api_router.post("/admin/articles/generate-real")
async def admin_generate_real_articles(_: Dict[str, Any] = Depends(require_admin)):
    """Generate 5 high-quality analytical articles based on real market data."""
    # Gather real market data for analysis
    stats = await build_platform_stats()
    
    # Get top markets by liquidity for each provider
    top_markets = []
    for provider in ["polymarket", "kalshi", "opinion", "manifold", "futuur"]:
        cursor = db.markets.find(
            {"provider": provider, "yes_price": {"$ne": None}},
            {"_id": 0, "title": 1, "yes_price": 1, "liquidity": 1, "volume_24h": 1, "provider": 1}
        ).sort([("liquidity", -1)]).limit(5)
        items = await cursor.to_list(length=5)
        top_markets.extend(items)
    
    arts = await llm_generate_real_analytics(stats, top_markets)
    
    created = 0
    now = now_utc()
    for a in arts:
        doc = {
            "id": str(uuid.uuid4()),
            "title_ru": safe_text(a.get("title_ru", ""), 260) or "",
            "title_en": safe_text(a.get("title_en", ""), 260) or "",
            "title_fr": safe_text(a.get("title_fr", ""), 260) or "",
            "title_es": safe_text(a.get("title_es", ""), 260) or "",
            "title_zh": safe_text(a.get("title_zh", ""), 260) or "",
            "excerpt_ru": safe_text(a.get("excerpt_ru", ""), 500) or "",
            "excerpt_en": safe_text(a.get("excerpt_en", ""), 500) or "",
            "excerpt_fr": safe_text(a.get("excerpt_fr", ""), 500) or "",
            "excerpt_es": safe_text(a.get("excerpt_es", ""), 500) or "",
            "excerpt_zh": safe_text(a.get("excerpt_zh", ""), 500) or "",
            "body_ru": safe_text(a.get("body_ru", ""), 20000) or "",
            "body_en": safe_text(a.get("body_en", ""), 20000) or "",
            "body_fr": safe_text(a.get("body_fr", ""), 20000) or "",
            "body_es": safe_text(a.get("body_es", ""), 20000) or "",
            "body_zh": safe_text(a.get("body_zh", ""), 20000) or "",
            "tags": a.get("tags", []) if isinstance(a.get("tags"), list) else [],
            "published_at": to_iso(now),
            "created_at": to_iso(now),
            "updated_at": to_iso(now),
        }
        await db.articles.insert_one(doc)
        created += 1
    
    return {"created": created}


# Comments
async def translate_comment(text: str, target_lang: str) -> Optional[str]:
    """Translate comment text to target language using LLM."""
    if not text or len(text.strip()) < 3:
        return None
    if target_lang == "en":
        return None  # No translation needed for English (assume original is English)
    
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        return None
    
    lang_names = {
        "ru": "Russian",
        "fr": "French", 
        "es": "Spanish",
        "zh": "Chinese (Simplified)",
        "hi": "Hindi"
    }
    
    target_name = lang_names.get(target_lang)
    if not target_name:
        return None
    
    try:
        chat = (
            LlmChat(api_key=api_key, session_id=f"translate-{uuid.uuid4()}", system_message="You are a translator. Translate the text naturally and preserve the original meaning and tone. Return only the translation, nothing else.")
            .with_model("openai", "gpt-4o-mini")
            .with_params(temperature=0.3, max_tokens=500, max_budget=0.5)
        )
        resp = await chat.send_message(UserMessage(text=f"Translate to {target_name}:\n\n{text}"))
        translated = resp if isinstance(resp, str) else str(resp)
        return translated.strip() if translated else None
    except Exception as e:
        print(f"Translation failed: {e}")
        return None


@api_router.get("/comments", response_model=List[CommentOut])
async def list_comments(entity_type: EntityType, entity_id: str, lang: str = "en"):
    cursor = (
        db.comments.find({"entity_type": entity_type, "entity_id": entity_id}, {"_id": 0})
        .sort([("created_at", -1)])
        .limit(200)
    )
    items = await cursor.to_list(length=200)
    out: List[CommentOut] = []
    
    # Translate comments if language is not English
    translate_lang = lang if lang in ["ru", "fr", "es", "zh", "hi"] else None
    
    for it in items:
        text_translated = None
        if translate_lang:
            # Check if we have cached translation
            translations_cache = it.get("translations", {})
            if translate_lang in translations_cache:
                text_translated = translations_cache[translate_lang]
            else:
                # Translate and cache (fire and forget for now)
                text_translated = await translate_comment(it.get("text", ""), translate_lang)
                if text_translated:
                    # Cache the translation
                    await db.comments.update_one(
                        {"id": it["id"]},
                        {"$set": {f"translations.{translate_lang}": text_translated}}
                    )
        
        out.append(
            CommentOut(
                id=it["id"],
                entity_type=it["entity_type"],
                entity_id=it["entity_id"],
                user_id=it["user_id"],
                user_display_name=it.get("user_display_name") or "User",
                text=it.get("text") or "",
                text_translated=text_translated,
                created_at=from_iso(it.get("created_at")),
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
# Daily Cron Job - Auto Update Content
# -----------------------------

@api_router.post("/cron/daily-update")
async def cron_daily_update(secret: str = ""):
    """Daily cron job to update markets and generate content. Call with ?secret=CRON_SECRET"""
    expected_secret = os.environ.get("CRON_SECRET", "daily-update-2026")
    if secret != expected_secret:
        raise HTTPException(status_code=403, detail="Invalid secret")
    
    results = {
        "markets_refreshed": 0,
        "articles_created": 0,
        "news_imported": 0,
        "errors": []
    }
    
    # 1. Refresh TOP-18 markets from each provider
    try:
        opinion_key = await get_opinion_apikey()
        futuur_token = await get_futuur_token()
        
        for provider in ["polymarket", "kalshi", "manifold"]:
            try:
                if provider == "polymarket":
                    markets = fetch_polymarket_markets(limit=18, offset=0)
                elif provider == "kalshi":
                    markets = fetch_kalshi_events(limit=18)
                elif provider == "manifold":
                    markets = fetch_manifold_markets(limit=18)
                else:
                    markets = []
                
                count = await upsert_markets(markets, translate=True)
                results["markets_refreshed"] += count
            except Exception as e:
                results["errors"].append(f"{provider}: {str(e)}")
        
        # Opinion and Futuur if keys available
        if opinion_key:
            try:
                markets = fetch_opinion_markets(limit=18, page=1, apikey=opinion_key)
                count = await upsert_markets(markets, translate=True)
                results["markets_refreshed"] += count
            except Exception as e:
                results["errors"].append(f"opinion: {str(e)}")
        
        if futuur_token:
            try:
                markets = fetch_futuur_markets(limit=18, offset=0, token=futuur_token)
                count = await upsert_markets(markets, translate=True)
                results["markets_refreshed"] += count
            except Exception as e:
                results["errors"].append(f"futuur: {str(e)}")
                
    except Exception as e:
        results["errors"].append(f"markets_refresh: {str(e)}")
    
    # 2. Generate 1 daily analytical article with humor
    try:
        article = await generate_daily_article()
        if article:
            results["articles_created"] = 1
    except Exception as e:
        results["errors"].append(f"article_generation: {str(e)}")
    
    # 3. Import 1 news item
    try:
        imported, errors = await import_news(limit=1)
        results["news_imported"] = imported
        if errors:
            results["errors"].extend([e.get("error", str(e)) for e in errors])
    except Exception as e:
        results["errors"].append(f"news_import: {str(e)}")
    
    return results


def fetch_trending_market_news(limit: int = 10) -> List[Dict[str, Any]]:
    """Fetch trending news about prediction markets from GDELT and other sources."""
    articles = []
    
    # Try GDELT Project API for global news
    try:
        keywords = ["prediction market", "polymarket", "kalshi", "betting odds", "election betting"]
        for keyword in keywords[:2]:  # Limit API calls
            url = f"https://api.gdeltproject.org/api/v2/doc/doc?query={keyword.replace(' ', '%20')}&mode=artlist&maxrecords=5&format=json"
            resp = _requests_get(url, timeout=15)
            if resp.status_code == 200:
                data = resp.json()
                for article in data.get("articles", [])[:3]:
                    title = article.get("title", "")
                    # Filter out non-English and irrelevant content
                    if title and len(title) > 20 and "prediksi" not in title.lower():
                        articles.append({
                            "title": title,
                            "url": article.get("url", ""),
                            "source": article.get("domain", ""),
                            "seendate": article.get("seendate", ""),
                        })
    except Exception as e:
        print(f"GDELT fetch failed: {e}")
    
    # Deduplicate by title similarity
    seen_titles = set()
    unique_articles = []
    for art in articles:
        title_key = art.get("title", "")[:50].lower()
        if title_key not in seen_titles:
            seen_titles.add(title_key)
            unique_articles.append(art)
    
    return unique_articles[:limit]


async def generate_daily_article() -> Optional[Dict[str, Any]]:
    """Generate a daily analytical article based on news trends with humor and irony."""
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        return None
    
    # Get trending news about prediction markets
    trending_news = fetch_trending_market_news(limit=10)
    
    # Get current market stats for context
    stats = await build_platform_stats()
    
    # Get top markets for inspiration
    cursor = db.markets.find(
        {"yes_price": {"$ne": None}},
        {"_id": 0, "title": 1, "yes_price": 1, "provider": 1}
    ).sort([("liquidity", -1)]).limit(10)
    top_markets = await cursor.to_list(length=10)
    
    # Get recent article titles to avoid repetition
    recent = await db.articles.find({}, {"_id": 0, "title_en": 1}).sort([("created_at", -1)]).limit(5).to_list(5)
    recent_titles = [a.get("title_en", "") for a in recent]
    
    # Format trending news for the prompt
    news_summary = []
    source_urls = []
    for news in trending_news[:5]:
        news_summary.append({
            "title": news.get("title", ""),
            "source": news.get("source", ""),
        })
        if news.get("url"):
            source_urls.append(news["url"])
    
    system = (
        "You are a witty financial journalist specializing in prediction markets. "
        "Write engaging articles with positive humor and light irony about market trends. "
        "Be informative yet entertaining. "
        "IMPORTANT: Keep each language version under 3000 characters. "
        "Include source URLs when relevant. "
        "Write in 6 languages: EN, RU (Cyrillic), FR, ES, ZH (Simplified), HI (Hindi Devanagari). "
        "Return STRICT JSON only."
    )
    
    import random
    topics = [
        "Daily Market Movers: What's Hot in Prediction Markets Today",
        "The Wisdom (and Folly) of the Crowd: Today's Market Insights",
        "Prediction Markets Pulse: Trends, Surprises, and Oddities",
        "Market Watch: Where Smart Money Meets Wild Speculation",
        "Today's Betting Odds: Serious Analysis with a Smile",
    ]
    
    prompt = {
        "task": f"Write an analytical article about prediction markets with the theme: {random.choice(topics)}",
        "trending_news": news_summary if news_summary else "Use current market data",
        "source_urls": source_urls[:3] if source_urls else [],
        "market_stats": stats,
        "top_markets": top_markets[:5],
        "recent_articles_to_avoid": recent_titles,
        "style": "positive humor with light irony, engaging and informative",
        "requirements": [
            "Max 3000 characters per language",
            "Include source URLs if available",
            "Positive and engaging tone",
            "Light irony about market predictions",
            "Reference specific market data and trends"
        ],
        "output": {
            "title_en": "Catchy English title",
            "title_ru": "Russian title (Cyrillic)",
            "title_fr": "French title",
            "title_es": "Spanish title", 
            "title_zh": "Chinese title",
            "title_hi": "Hindi title (Devanagari)",
            "excerpt_en": "2-3 sentence hook",
            "excerpt_ru": "Russian",
            "excerpt_fr": "French",
            "excerpt_es": "Spanish",
            "excerpt_zh": "Chinese",
            "excerpt_hi": "Hindi",
            "body_en": "Full article (max 3000 chars)",
            "body_ru": "Russian version",
            "body_fr": "French version",
            "body_es": "Spanish version",
            "body_zh": "Chinese version",
            "body_hi": "Hindi version",
            "source_url": "Primary source URL if available",
            "tags": ["daily", "analysis", "markets"]
        }
    }
    
    chat = (
        LlmChat(api_key=api_key, session_id=f"daily-article-{uuid.uuid4()}", system_message=system)
        .with_model("openai", "gpt-4o")
        .with_params(
            response_format={"type": "json_object"},
            temperature=0.7,
            max_tokens=6000,
            max_budget=5,
        )
    )
    
    resp = await chat.send_message(UserMessage(text=str(prompt)))
    text = resp if isinstance(resp, str) else str(resp)
    
    import json
    try:
        data = json.loads(text)
    except:
        m = re.search(r"\{.*\}", text, flags=re.S)
        if m:
            data = json.loads(m.group(0))
        else:
            return None
    
    now = now_utc()
    doc = {
        "id": str(uuid.uuid4()),
        "title_ru": safe_text(data.get("title_ru", ""), 260) or "",
        "title_en": safe_text(data.get("title_en", ""), 260) or "",
        "title_fr": safe_text(data.get("title_fr", ""), 260) or "",
        "title_es": safe_text(data.get("title_es", ""), 260) or "",
        "title_zh": safe_text(data.get("title_zh", ""), 260) or "",
        "title_hi": safe_text(data.get("title_hi", ""), 260) or "",
        "excerpt_ru": safe_text(data.get("excerpt_ru", ""), 500) or "",
        "excerpt_en": safe_text(data.get("excerpt_en", ""), 500) or "",
        "excerpt_fr": safe_text(data.get("excerpt_fr", ""), 500) or "",
        "excerpt_es": safe_text(data.get("excerpt_es", ""), 500) or "",
        "excerpt_zh": safe_text(data.get("excerpt_zh", ""), 500) or "",
        "excerpt_hi": safe_text(data.get("excerpt_hi", ""), 500) or "",
        "body_ru": safe_text(data.get("body_ru", ""), 5000) or "",
        "body_en": safe_text(data.get("body_en", ""), 5000) or "",
        "body_fr": safe_text(data.get("body_fr", ""), 5000) or "",
        "body_es": safe_text(data.get("body_es", ""), 5000) or "",
        "body_zh": safe_text(data.get("body_zh", ""), 5000) or "",
        "body_hi": safe_text(data.get("body_hi", ""), 5000) or "",
        "source_url": data.get("source_url", source_urls[0] if source_urls else ""),
        "tags": data.get("tags", ["reddit", "community", "analysis"]),
        "published_at": to_iso(now),
        "created_at": to_iso(now),
        "updated_at": to_iso(now),
    }
    await db.articles.insert_one(doc)
    return doc


# -----------------------------
# Coercers
# -----------------------------


def _coerce_news_out(doc: Dict[str, Any]) -> NewsOut:
    def _g(k: str) -> str:
        return doc.get(k) or ""

    return NewsOut(
        id=doc["id"],
        title_ru=_g("title_ru"),
        title_en=_g("title_en"),
        title_fr=_g("title_fr") or _g("title_en"),
        title_es=_g("title_es") or _g("title_en"),
        title_zh=_g("title_zh") or _g("title_en"),
        summary_ru=_g("summary_ru"),
        summary_en=_g("summary_en"),
        summary_fr=_g("summary_fr") or _g("summary_en"),
        summary_es=_g("summary_es") or _g("summary_en"),
        summary_zh=_g("summary_zh") or _g("summary_en"),
        body_ru=_g("body_ru"),
        body_en=_g("body_en"),
        body_fr=_g("body_fr") or _g("body_en"),
        body_es=_g("body_es") or _g("body_en"),
        body_zh=_g("body_zh") or _g("body_en"),
        source_url=_g("source_url"),
        tags=doc.get("tags") or [],
        published_at=from_iso(doc.get("published_at")),
        created_at=from_iso(doc.get("created_at")),
        updated_at=from_iso(doc.get("updated_at")),
    )


def _coerce_article_out(doc: Dict[str, Any]) -> ArticleOut:
    def _g(k: str) -> str:
        return doc.get(k) or ""

    return ArticleOut(
        id=doc["id"],
        title_ru=_g("title_ru"),
        title_en=_g("title_en"),
        title_fr=_g("title_fr") or _g("title_en"),
        title_es=_g("title_es") or _g("title_en"),
        title_zh=_g("title_zh") or _g("title_en"),
        excerpt_ru=_g("excerpt_ru"),
        excerpt_en=_g("excerpt_en"),
        excerpt_fr=_g("excerpt_fr") or _g("excerpt_en"),
        excerpt_es=_g("excerpt_es") or _g("excerpt_en"),
        excerpt_zh=_g("excerpt_zh") or _g("excerpt_en"),
        body_ru=_g("body_ru"),
        body_en=_g("body_en"),
        body_fr=_g("body_fr") or _g("body_en"),
        body_es=_g("body_es") or _g("body_en"),
        body_zh=_g("body_zh") or _g("body_en"),
        tags=doc.get("tags") or [],
        published_at=from_iso(doc.get("published_at")),
        created_at=from_iso(doc.get("created_at")),
        updated_at=from_iso(doc.get("updated_at")),
    )


# Include router
app.include_router(api_router)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
