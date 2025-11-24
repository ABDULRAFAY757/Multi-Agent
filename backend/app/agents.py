"""
Enterprise-Grade Multi-Agent AI System for Market Intelligence
================================================================
Fixed and improved version with proper error handling and API compatibility

Version: 2.1.0 - FIXED
"""

import os
import json
import logging
import time
from datetime import datetime
from typing import Dict, List, Any, Optional
from enum import Enum
from dataclasses import dataclass, asdict
from functools import wraps
from abc import ABC, abstractmethod

# Third-party imports with better error handling
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    print("⚠️  openai package not installed. Run: pip install openai")
    OPENAI_AVAILABLE = False

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    print("⚠️  requests package not installed. Run: pip install requests")
    REQUESTS_AVAILABLE = False


# ============================================================================
# CONFIGURATION & CONSTANTS
# ============================================================================

class Config:
    """Centralized configuration management"""
    # API Keys - Replace with your actual keys
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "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")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY", "4806efd54e5f4bd391732359d7ae5ec5")
    ALPHA_VANTAGE_KEY = os.getenv("ALPHA_VANTAGE_KEY", "3F0EJA1NREJH4JMU")
    
    # Model configuration - Updated for new API
    DEFAULT_MODEL = "gpt-4o-mini"  # More cost-effective
    FALLBACK_MODEL = "gpt-3.5-turbo"
    
    # API endpoints
    NEWS_API_BASE = "https://newsapi.org/v2/"
    ALPHA_VANTAGE_BASE = "https://www.alphavantage.co/query"
    
    # Request settings
    REQUEST_TIMEOUT = 30
    MAX_RETRIES = 3
    RETRY_DELAY = 2
    
    # Cache settings
    CACHE_ENABLED = True
    CACHE_TTL = 300  # 5 minutes
    
    # Logging
    LOG_LEVEL = logging.INFO
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'


class AgentType(Enum):
    """Enumeration of available agent types"""
    MARKET_RESEARCH = "market_research"
    NEWS_FETCH = "news"
    STOCK_DATA = "stock"


@dataclass
class AgentResponse:
    """Standardized agent response structure"""
    agent_name: str
    agent_type: str
    status: str
    data: Any
    timestamp: str
    error: Optional[str] = None
    execution_time: Optional[float] = None
    
    def to_dict(self) -> Dict:
        return asdict(self)


# ============================================================================
# LOGGING SETUP
# ============================================================================

def setup_logging(log_level=Config.LOG_LEVEL):
    """Configure logging system"""
    logging.basicConfig(
        level=log_level,
        format=Config.LOG_FORMAT,
        handlers=[logging.StreamHandler()]
    )
    return logging.getLogger(__name__)

logger = setup_logging()


# ============================================================================
# UTILITIES & DECORATORS
# ============================================================================

class SimpleCache:
    """Simple in-memory cache with TTL"""
    def __init__(self, ttl: int = Config.CACHE_TTL):
        self.cache = {}
        self.ttl = ttl
    
    def get(self, key: str) -> Optional[Any]:
        if key in self.cache:
            value, timestamp = self.cache[key]
            if time.time() - timestamp < self.ttl:
                logger.debug(f"Cache hit for key: {key}")
                return value
            else:
                del self.cache[key]
        return None
    
    def set(self, key: str, value: Any):
        self.cache[key] = (value, time.time())
        logger.debug(f"Cache set for key: {key}")
    
    def clear(self):
        self.cache.clear()
        logger.info("Cache cleared")


def retry_on_failure(max_retries: int = Config.MAX_RETRIES, delay: int = Config.RETRY_DELAY):
    """Decorator for automatic retry on failure"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        logger.error(f"All {max_retries} attempts failed for {func.__name__}: {e}")
                        raise
                    logger.warning(f"Attempt {attempt + 1} failed for {func.__name__}, retrying in {delay}s...")
                    time.sleep(delay)
            return None
        return wrapper
    return decorator


def validate_api_keys():
    """Validate that required API keys are present"""
    keys_status = {
        "OPENAI_API_KEY": bool(Config.OPENAI_API_KEY),
        "NEWS_API_KEY": bool(Config.NEWS_API_KEY),
        "ALPHA_VANTAGE_KEY": bool(Config.ALPHA_VANTAGE_KEY)
    }
    
    missing_keys = [name for name, present in keys_status.items() if not present]
    
    if missing_keys:
        logger.warning(f"Missing API keys: {', '.join(missing_keys)}")
        return False
    return True


# ============================================================================
# BASE AGENT CLASS
# ============================================================================

class BaseAgent(ABC):
    """Abstract base class for all agents"""
    
    def __init__(self, name: str, agent_type: AgentType):
        self.name = name
        self.agent_type = agent_type
        self.cache = SimpleCache() if Config.CACHE_ENABLED else None
        logger.info(f"Initialized {self.name}")
    
    @abstractmethod
    def execute(self, query: str, **kwargs) -> AgentResponse:
        """Execute the agent's primary function"""
        pass
    
    def _create_response(self, status: str, data: Any, error: Optional[str] = None, 
                        execution_time: Optional[float] = None) -> AgentResponse:
        """Create standardized agent response"""
        return AgentResponse(
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status=status,
            data=data,
            timestamp=datetime.now().isoformat(),
            error=error,
            execution_time=execution_time
        )
    
    def _get_from_cache(self, key: str) -> Optional[Any]:
        """Get data from cache if available"""
        if self.cache:
            return self.cache.get(key)
        return None
    
    def _set_to_cache(self, key: str, value: Any):
        """Set data to cache"""
        if self.cache:
            self.cache.set(key, value)


# ============================================================================
# MARKET RESEARCH AGENT
# ============================================================================

class MarketResearchAgent(BaseAgent):
    """Market research and analysis agent"""
    
    def __init__(self, model: str = Config.DEFAULT_MODEL):
        super().__init__("Market Research Agent", AgentType.MARKET_RESEARCH)
        self.model = model
        self.client = None
        
        if OPENAI_AVAILABLE and Config.OPENAI_API_KEY:
            try:
                self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
                logger.info("OpenAI client initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI client: {e}")
    
    @retry_on_failure(max_retries=2)
    def execute(self, query: str, **kwargs) -> AgentResponse:
        """Perform market research and analysis"""
        logger.info(f"🔍 [{self.name}] Analyzing: {query}")
        
        # Check cache
        cache_key = f"market_{hash(query)}"
        cached_result = self._get_from_cache(cache_key)
        if cached_result:
            return self._create_response("success", cached_result)
        
        start_time = time.time()
        
        try:
            analysis = self._perform_analysis(query)
            execution_time = time.time() - start_time
            
            result = {
                "query": query,
                "analysis": analysis,
                "categories": self._extract_categories(analysis),
                "timestamp": datetime.now().isoformat()
            }
            
            # Cache the result
            self._set_to_cache(cache_key, result)
            
            return self._create_response("success", result, execution_time=execution_time)
            
        except Exception as e:
            logger.error(f"Market research error: {e}")
            return self._create_response("error", None, error=str(e))
    
    def _perform_analysis(self, query: str) -> str:
        """Perform AI-powered market analysis"""
        if not self.client:
            return self._fallback_analysis(query)
        
        prompt = self._build_analysis_prompt(query)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system", 
                        "content": """You are an expert market research analyst with expertise in:
                        - Market trends and forecasting
                        - Competitive landscape analysis
                        - SWOT and PESTEL analysis
                        - Industry dynamics
                        - Consumer behavior and segmentation
                        
                        Provide data-driven, actionable insights."""
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1500
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.warning(f"OpenAI API error: {e}")
            return self._fallback_analysis(query)
    
    def _build_analysis_prompt(self, query: str) -> str:
        """Build analysis prompt"""
        return f"""Conduct a market research analysis for: {query}

Please provide:

1. **Market Overview**
   - Market size and growth trends
   - Key market segments

2. **Competitive Landscape**
   - Major players and market share
   - Competitive advantages

3. **SWOT Analysis**
   - Key strengths and opportunities
   - Main weaknesses and threats

4. **Market Trends**
   - Technology and innovation trends
   - Consumer behavior shifts

5. **Strategic Recommendations**
   - Key opportunities
   - Risk mitigation strategies

Provide actionable insights with data points where possible."""
    
    def _fallback_analysis(self, query: str) -> str:
        """Basic analysis when AI unavailable"""
        return f"""Market Analysis for: {query}

This is a basic analysis template. For AI-powered insights, configure your OpenAI API key.

**Recommended Research Areas:**

1. **Market Size & Growth**
   - Current market valuation
   - Historical growth rates (5-year CAGR)
   - Projected growth trends

2. **Key Players**
   - Market leaders and their positioning
   - Emerging competitors
   - Market concentration

3. **Customer Segments**
   - Primary target demographics
   - Customer needs and pain points
   - Buying behavior patterns

4. **Trends & Drivers**
   - Technology innovations
   - Regulatory changes
   - Economic factors

5. **Opportunities & Risks**
   - Market entry opportunities
   - Potential threats
   - Strategic considerations

For detailed analysis, please provide your OpenAI API key in the configuration."""
    
    def _extract_categories(self, analysis: str) -> List[str]:
        """Extract key categories from analysis"""
        categories = []
        keywords = ["market", "competition", "trends", "swot", "recommendation", "growth"]
        
        analysis_lower = analysis.lower()
        for keyword in keywords:
            if keyword in analysis_lower:
                categories.append(keyword.title())
        
        return categories if categories else ["General Analysis"]


# ============================================================================
# NEWS FETCH AGENT
# ============================================================================

class NewsAgent(BaseAgent):
    """News fetching and analysis agent"""
    
    def __init__(self):
        super().__init__("News Fetch Agent", AgentType.NEWS_FETCH)
        self.api_key = Config.NEWS_API_KEY
        self.base_url = Config.NEWS_API_BASE
    
    @retry_on_failure(max_retries=2)
    def execute(self, query: str, **kwargs) -> AgentResponse:
        """Fetch and analyze latest news"""
        num_articles = kwargs.get('num_articles', 10)
        logger.info(f"📰 [{self.name}] Fetching news for: {query}")
        
        # Check cache
        cache_key = f"news_{hash(query)}_{num_articles}"
        cached_result = self._get_from_cache(cache_key)
        if cached_result:
            return self._create_response("success", cached_result)
        
        start_time = time.time()
        
        try:
            if not REQUESTS_AVAILABLE:
                raise ImportError("requests library not available")
            
            if not self.api_key:
                raise ValueError("NewsAPI key not configured")
            
            articles = self._fetch_from_api(query, num_articles)
            execution_time = time.time() - start_time
            
            if articles:
                analyzed_data = self._analyze_news(articles)
                
                result = {
                    "query": query,
                    "total_articles": len(articles),
                    "articles": articles[:5],  # Return top 5 for brevity
                    "analysis": analyzed_data,
                    "sources": list(set(article['source'] for article in articles if article['source'])),
                    "timestamp": datetime.now().isoformat()
                }
                
                # Cache the result
                self._set_to_cache(cache_key, result)
                
                return self._create_response("success", result, execution_time=execution_time)
            else:
                return self._create_response("error", None, error="No articles found")
                
        except Exception as e:
            logger.error(f"News fetch error: {e}")
            # Return fallback data
            fallback_data = self._get_fallback_news(query)
            return self._create_response("warning", fallback_data, error=f"Using fallback data: {str(e)}")
    
    def _fetch_from_api(self, query: str, num_articles: int) -> List[Dict]:
        """Fetch news from NewsAPI"""
        url = f"{self.base_url}everything"
        params = {
            "q": query,
            "apiKey": self.api_key,
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": min(num_articles, 100)  # API limit
        }
        
        response = requests.get(url, params=params, timeout=Config.REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        
        if data.get("status") == "ok":
            articles = []
            for article in data.get("articles", [])[:num_articles]:
                articles.append({
                    "title": article.get("title", "N/A"),
                    "description": article.get("description", "N/A"),
                    "source": article.get("source", {}).get("name", "Unknown"),
                    "url": article.get("url", ""),
                    "publishedAt": article.get("publishedAt", ""),
                    "author": article.get("author", "Unknown")
                })
            return articles
        else:
            logger.error(f"NewsAPI error: {data.get('message')}")
            return []
    
    def _analyze_news(self, articles: List[Dict]) -> Dict:
        """Analyze news articles for insights"""
        if not articles:
            return {}
        
        # Simple sentiment analysis
        positive_keywords = ["growth", "profit", "gain", "success", "win", "up", "rise", "surge", "boost"]
        negative_keywords = ["loss", "decline", "fall", "fail", "down", "drop", "crisis", "crash", "plunge"]
        
        sentiment_score = 0
        for article in articles:
            text = f"{article['title']} {article['description']}".lower()
            sentiment_score += sum(1 for word in positive_keywords if word in text)
            sentiment_score -= sum(1 for word in negative_keywords if word in text)
        
        avg_sentiment = sentiment_score / len(articles) if articles else 0
        
        if avg_sentiment > 0.5:
            sentiment = "positive"
        elif avg_sentiment < -0.5:
            sentiment = "negative"
        else:
            sentiment = "neutral"
        
        return {
            "sentiment": sentiment,
            "sentiment_score": round(avg_sentiment, 2),
            "total_articles_analyzed": len(articles),
            "date_range": {
                "latest": articles[0]['publishedAt'] if articles else None,
                "oldest": articles[-1]['publishedAt'] if articles else None
            }
        }
    
    def _get_fallback_news(self, query: str) -> Dict:
        """Provide fallback news data"""
        return {
            "query": query,
            "total_articles": 0,
            "articles": [],
            "analysis": {
                "sentiment": "unknown",
                "sentiment_score": 0
            },
            "message": "Unable to fetch live news. Please check your NewsAPI key configuration.",
            "timestamp": datetime.now().isoformat()
        }


# ============================================================================
# STOCK DATA AGENT
# ============================================================================

class StockDataAgent(BaseAgent):
    """Stock data fetching and analysis agent"""
    
    def __init__(self, model: str = Config.DEFAULT_MODEL):
        super().__init__("Stock Data Agent", AgentType.STOCK_DATA)
        self.api_key = Config.ALPHA_VANTAGE_KEY
        self.base_url = Config.ALPHA_VANTAGE_BASE
        self.model = model
        self.client = None
        
        if OPENAI_AVAILABLE and Config.OPENAI_API_KEY:
            try:
                self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI client: {e}")
    
    @retry_on_failure(max_retries=2)
    def execute(self, query: str, **kwargs) -> AgentResponse:
        """Fetch and analyze stock data"""
        symbol = kwargs.get('symbol', self._extract_symbol(query))
        logger.info(f"📈 [{self.name}] Fetching data for: {symbol}")
        
        # Check cache
        cache_key = f"stock_{symbol}"
        cached_result = self._get_from_cache(cache_key)
        if cached_result:
            return self._create_response("success", cached_result)
        
        start_time = time.time()
        
        try:
            if not REQUESTS_AVAILABLE:
                raise ImportError("requests library not available")
            
            if not self.api_key:
                raise ValueError("Alpha Vantage API key not configured")
            
            stock_data = self._fetch_stock_data(symbol)
            execution_time = time.time() - start_time
            
            if stock_data and stock_data.get('quote'):
                # Perform analysis
                ai_analysis = self._perform_stock_analysis(symbol, stock_data)
                technical_indicators = self._calculate_indicators(stock_data)
                
                result = {
                    "symbol": symbol,
                    "stock_data": stock_data,
                    "ai_analysis": ai_analysis,
                    "technical_indicators": technical_indicators,
                    "timestamp": datetime.now().isoformat()
                }
                
                # Cache the result
                self._set_to_cache(cache_key, result)
                
                return self._create_response("success", result, execution_time=execution_time)
            else:
                fallback_data = self._get_fallback_stock_data(symbol)
                return self._create_response("warning", fallback_data, 
                    error=f"Limited data available for {symbol}")
                
        except Exception as e:
            logger.error(f"Stock data error: {e}")
            fallback_data = self._get_fallback_stock_data(symbol)
            return self._create_response("error", fallback_data, error=str(e))
    
    def _fetch_stock_data(self, symbol: str) -> Dict:
        """Fetch stock data from Alpha Vantage"""
        result = {
            "quote": {},
            "overview": {},
            "time_series": {}
        }
        
        try:
            # Fetch quote
            result["quote"] = self._fetch_quote(symbol)
            
            # Fetch overview (may hit rate limits)
            try:
                result["overview"] = self._fetch_overview(symbol)
            except Exception as e:
                logger.warning(f"Could not fetch overview: {e}")
            
            # Fetch time series (may hit rate limits)
            try:
                result["time_series"] = self._fetch_time_series(symbol)
            except Exception as e:
                logger.warning(f"Could not fetch time series: {e}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error fetching stock data: {e}")
            raise
    
    def _fetch_quote(self, symbol: str) -> Dict:
        """Fetch current quote"""
        params = {
            "function": "GLOBAL_QUOTE",
            "symbol": symbol,
            "apikey": self.api_key
        }
        
        response = requests.get(self.base_url, params=params, timeout=Config.REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        
        quote = data.get("Global Quote", {})
        if not quote:
            logger.warning(f"No quote data returned for {symbol}")
        
        return quote
    
    def _fetch_overview(self, symbol: str) -> Dict:
        """Fetch company overview"""
        params = {
            "function": "OVERVIEW",
            "symbol": symbol,
            "apikey": self.api_key
        }
        
        response = requests.get(self.base_url, params=params, timeout=Config.REQUEST_TIMEOUT)
        response.raise_for_status()
        return response.json()
    
    def _fetch_time_series(self, symbol: str) -> Dict:
        """Fetch time series data"""
        params = {
            "function": "TIME_SERIES_DAILY",
            "symbol": symbol,
            "apikey": self.api_key,
            "outputsize": "compact"
        }
        
        response = requests.get(self.base_url, params=params, timeout=Config.REQUEST_TIMEOUT)
        response.raise_for_status()
        return response.json().get("Time Series (Daily)", {})
    
    def _perform_stock_analysis(self, symbol: str, stock_data: Dict) -> str:
        """Perform AI-powered stock analysis"""
        if not self.client:
            return self._fallback_stock_analysis(symbol, stock_data)
        
        # Prepare data summary
        quote = stock_data.get("quote", {})
        overview = stock_data.get("overview", {})
        
        data_summary = f"""
Symbol: {symbol}
Price: {quote.get('05. price', 'N/A')}
Change: {quote.get('09. change', 'N/A')}
Volume: {quote.get('06. volume', 'N/A')}
Company: {overview.get('Name', 'N/A')}
Sector: {overview.get('Sector', 'N/A')}
Market Cap: {overview.get('MarketCapitalization', 'N/A')}
P/E Ratio: {overview.get('PERatio', 'N/A')}
"""
        
        prompt = f"""Analyze this stock data for {symbol}:

{data_summary}

Provide a brief analysis covering:
1. Current performance summary
2. Key financial metrics interpretation
3. Investment outlook (short & long term)
4. Main risks to consider

Keep it concise and actionable."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert financial analyst providing stock analysis."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=800
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.warning(f"AI analysis error: {e}")
            return self._fallback_stock_analysis(symbol, stock_data)
    
    def _fallback_stock_analysis(self, symbol: str, stock_data: Dict) -> str:
        """Basic analysis when AI unavailable"""
        quote = stock_data.get("quote", {})
        overview = stock_data.get("overview", {})
        
        price = quote.get("05. price", "N/A")
        change = quote.get("09. change", "N/A")
        change_pct = quote.get("10. change percent", "N/A")
        volume = quote.get("06. volume", "N/A")
        
        analysis = f"""Stock Analysis for {symbol}:

**Current Performance:**
- Price: ${price}
- Change: {change} ({change_pct})
- Volume: {volume}

**Company Info:**
- Name: {overview.get('Name', 'N/A')}
- Sector: {overview.get('Sector', 'N/A')}
- Industry: {overview.get('Industry', 'N/A')}
- Market Cap: ${overview.get('MarketCapitalization', 'N/A')}

**Key Metrics:**
- P/E Ratio: {overview.get('PERatio', 'N/A')}
- EPS: {overview.get('EPS', 'N/A')}
- Dividend Yield: {overview.get('DividendYield', 'N/A')}

For AI-powered detailed analysis, please configure your OpenAI API key."""
        
        return analysis
    
    def _calculate_indicators(self, stock_data: Dict) -> Dict:
        """Calculate technical indicators"""
        time_series = stock_data.get("time_series", {})
        quote = stock_data.get("quote", {})
        
        if not time_series and not quote:
            return {
                "message": "Insufficient data for technical indicators"
            }
        
        # Get current price from quote
        current_price = quote.get("05. price")
        if current_price:
            try:
                current_price = float(current_price)
            except:
                current_price = None
        
        # Get recent prices from time series
        prices = []
        for date_key in sorted(time_series.keys(), reverse=True)[:20]:
            try:
                close_price = float(time_series[date_key].get("4. close", 0))
                if close_price > 0:
                    prices.append(close_price)
            except:
                continue
        
        if not prices and current_price:
            return {
                "current_price": current_price,
                "message": "Limited historical data available"
            }
        
        if len(prices) < 2:
            return {
                "current_price": current_price or "N/A",
                "message": "Insufficient data for trend analysis"
            }
        
        # Calculate indicators
        sma_5 = sum(prices[:5]) / 5 if len(prices) >= 5 else None
        sma_20 = sum(prices) / len(prices)
        price_change_pct = ((prices[0] - prices[-1]) / prices[-1]) * 100
        
        return {
            "current_price": current_price or prices[0],
            "sma_5": round(sma_5, 2) if sma_5 else None,
            "sma_20": round(sma_20, 2),
            "price_change_20d_pct": round(price_change_pct, 2),
            "trend": "upward" if price_change_pct > 2 else "downward" if price_change_pct < -2 else "sideways",
            "data_points": len(prices)
        }
    
    def _extract_symbol(self, query: str) -> str:
        """Extract stock symbol from query"""
        words = query.upper().split()
        
        # Common stock symbols
        common_symbols = {
            "APPLE": "AAPL", "GOOGLE": "GOOGL", "MICROSOFT": "MSFT",
            "AMAZON": "AMZN", "TESLA": "TSLA", "META": "META",
            "NVIDIA": "NVDA", "NETFLIX": "NFLX"
        }
        
        # Check for company names
        for word in words:
            if word in common_symbols:
                return common_symbols[word]
        
        # Check for ticker symbols
        for word in words:
            clean_word = ''.join(c for c in word if c.isalpha())
            if 1 <= len(clean_word) <= 5 and clean_word.isalpha():
                return clean_word
        
        return "AAPL"  # Default
    
    def _get_fallback_stock_data(self, symbol: str) -> Dict:
        """Provide fallback stock data"""
        return {
            "symbol": symbol,
            "stock_data": {
                "quote": {},
                "overview": {},
                "time_series": {}
            },
            "ai_analysis": f"Unable to fetch live data for {symbol}. Please check your Alpha Vantage API key.",
            "technical_indicators": {
                "message": "No data available"
            },
            "timestamp": datetime.now().isoformat()
        }


# ============================================================================
# MAIN ORCHESTRATOR
# ============================================================================

class MainAgent:
    """Main orchestrator agent"""
    
    def __init__(self, model: str = Config.DEFAULT_MODEL):
        self.name = "Main Orchestrator Agent"
        self.model = model
        
        # Initialize sub-agents
        self.agents = {
            AgentType.MARKET_RESEARCH: MarketResearchAgent(model),
            AgentType.NEWS_FETCH: NewsAgent(),
            AgentType.STOCK_DATA: StockDataAgent(model)
        }
        
        self.client = None
        if OPENAI_AVAILABLE and Config.OPENAI_API_KEY:
            try:
                self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI client: {e}")
        
        logger.info(f"✅ {self.name} initialized with {len(self.agents)} sub-agents")
    
    def process_query(self, query: str, agents_to_use: Optional[List[AgentType]] = None) -> Dict[str, Any]:
        """Process query with intelligent agent coordination"""
        logger.info(f"\n{'='*80}")
        logger.info(f"🤖 [{self.name}] Processing query: {query}")
        logger.info(f"{'='*80}")
        
        start_time = time.time()
        
        # Determine which agents to activate
        if agents_to_use is None:
            agents_to_use = self._determine_agents(query)
        
        logger.info(f"\n📋 Activating {len(agents_to_use)} agent(s): {[a.value for a in agents_to_use]}")
        
        # Initialize results
        results = {
            "query": query,
            "timestamp": datetime.now().isoformat(),
            "agents_activated": [agent.value for agent in agents_to_use],
            "agent_responses": {}
        }
        
        # Execute each agent
        for agent_type in agents_to_use:
            try:
                agent = self.agents[agent_type]
                
                # Prepare agent-specific parameters
                kwargs = {}
                if agent_type == AgentType.STOCK_DATA:
                    kwargs['symbol'] = self._extract_stock_symbol(query)
                elif agent_type == AgentType.NEWS_FETCH:
                    kwargs['num_articles'] = 10
                
                # Execute agent
                response = agent.execute(query, **kwargs)
                results["agent_responses"][agent_type.value] = response.to_dict()
                
            except Exception as e:
                logger.error(f"Error executing {agent_type.value}: {e}")
                results["agent_responses"][agent_type.value] = {
                    "status": "error",
                    "error": str(e),
                    "agent_name": agent_type.value,
                    "agent_type": agent_type.value
                }
        
        # Synthesize final response
        final_response = self._synthesize_response(results)
        results["final_response"] = final_response
        
        # Calculate total execution time
        total_time = time.time() - start_time
        results["total_execution_time"] = round(total_time, 2)
        
        logger.info(f"\n✅ Query processed in {total_time:.2f}s")
        
        return results
    
    def _determine_agents(self, query: str) -> List[AgentType]:
        """Intelligently determine which agents are needed"""
        query_lower = query.lower()
        agents = []
        
        # Keyword matching with scoring
        agent_keywords = {
            AgentType.MARKET_RESEARCH: ["market", "industry", "competitor", "analysis", 
                                       "trend", "swot", "research", "landscape"],
            AgentType.NEWS_FETCH: ["news", "latest", "recent", "update", "headline", 
                                  "article", "press"],
            AgentType.STOCK_DATA: ["stock", "price", "ticker", "share", "trading", 
                                  "quote", "financial"]
        }
        
        # Score each agent
        agent_scores = {}
        for agent_type, keywords in agent_keywords.items():
            score = sum(1 for keyword in keywords if keyword in query_lower)
            agent_scores[agent_type] = score
        
        # Select agents with positive scores
        for agent_type, score in agent_scores.items():
            if score > 0:
                agents.append(agent_type)
        
        # Default behavior if no matches
        if not agents:
            if self._contains_stock_symbol(query):
                agents = [AgentType.STOCK_DATA, AgentType.NEWS_FETCH]
            else:
                agents = [AgentType.MARKET_RESEARCH]
        
        return agents
    
    def _contains_stock_symbol(self, query: str) -> bool:
        """Check if query contains a potential stock symbol"""
        words = query.upper().split()
        common_symbols = {"AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "META", "NVDA"}
        
        for word in words:
            clean_word = ''.join(c for c in word if c.isalpha())
            if clean_word in common_symbols:
                return True
            if 1 <= len(clean_word) <= 5 and clean_word.isalpha():
                return True
        return False
    
    def _extract_stock_symbol(self, query: str) -> str:
        """Extract stock symbol from query"""
        words = query.upper().split()
        
        # Common mappings
        company_to_symbol = {
            "APPLE": "AAPL", "GOOGLE": "GOOGL", "MICROSOFT": "MSFT",
            "AMAZON": "AMZN", "TESLA": "TSLA", "META": "META",
            "NVIDIA": "NVDA", "NETFLIX": "NFLX"
        }
        
        for word in words:
            if word in company_to_symbol:
                return company_to_symbol[word]
        
        for word in words:
            clean_word = ''.join(c for c in word if c.isalpha())
            if 1 <= len(clean_word) <= 5 and clean_word.isalpha():
                return clean_word
        
        return "AAPL"
    
    def _synthesize_response(self, results: Dict) -> str:
        """Synthesize all agent responses"""
        if not self.client:
            return self._fallback_synthesis(results)
        
        # Prepare summaries
        agent_summaries = []
        for agent_type, response in results.get("agent_responses", {}).items():
            if response.get("status") in ["success", "warning"]:
                data = response.get("data", {})
                summary = f"\n**{agent_type.upper()}:**\n"
                summary += json.dumps(data, indent=2)[:800]
                agent_summaries.append(summary)
        
        if not agent_summaries:
            return self._fallback_synthesis(results)
        
        prompt = f"""Synthesize these agent results into a clear summary:

QUERY: {results['query']}

AGENT RESULTS:
{''.join(agent_summaries)}

Provide:
1. Executive Summary - Direct answer to the query
2. Key Insights - Most important findings
3. Recommendations - Actionable next steps

Keep it concise and professional."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at synthesizing data from multiple sources."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Synthesis error: {e}")
            return self._fallback_synthesis(results)
    
    def _fallback_synthesis(self, results: Dict) -> str:
        """Fallback synthesis"""
        synthesis = f"""RESULTS SUMMARY
{'='*80}

Query: {results['query']}
Timestamp: {results['timestamp']}
Agents Used: {', '.join(results['agents_activated'])}

"""
        
        for agent_type, response in results.get("agent_responses", {}).items():
            synthesis += f"\n{agent_type.upper()}:\n{'-'*40}\n"
            
            if response.get("status") in ["success", "warning"]:
                data = response.get("data", {})
                
                if "market_research" in agent_type:
                    analysis = data.get('analysis', 'N/A')
                    synthesis += f"Analysis: {analysis[:500]}...\n"
                    
                elif "news" in agent_type:
                    synthesis += f"Articles Found: {data.get('total_articles', 0)}\n"
                    synthesis += f"Sentiment: {data.get('analysis', {}).get('sentiment', 'N/A')}\n"
                    articles = data.get('articles', [])
                    if articles:
                        synthesis += f"\nTop Headlines:\n"
                        for i, article in enumerate(articles[:3], 1):
                            synthesis += f"  {i}. {article.get('title', 'N/A')}\n"
                    
                elif "stock" in agent_type:
                    synthesis += f"Symbol: {data.get('symbol', 'N/A')}\n"
                    indicators = data.get('technical_indicators', {})
                    synthesis += f"Current Price: ${indicators.get('current_price', 'N/A')}\n"
                    synthesis += f"Trend: {indicators.get('trend', 'N/A')}\n"
                    synthesis += f"\nAnalysis:\n{data.get('ai_analysis', 'N/A')[:400]}\n"
            else:
                synthesis += f"Error: {response.get('error', 'Unknown error')}\n"
            
            synthesis += "\n"
        
        return synthesis


# ============================================================================
# REPORTING & CLI
# ============================================================================

class ReportGenerator:
    """Generate reports from agent results"""
    
    @staticmethod
    def print_summary(results: Dict):
        """Print formatted summary"""
        print("\n" + "="*80)
        print("📊 RESULTS SUMMARY")
        print("="*80)
        
        print(f"\n📝 Query: {results.get('query', 'N/A')}")
        print(f"⏱️  Execution Time: {results.get('total_execution_time', 'N/A')}s")
        print(f"🤖 Agents Used: {', '.join(results.get('agents_activated', []))}")
        
        print("\n" + "-"*80)
        print("🎯 SYNTHESIZED RESPONSE")
        print("-"*80)
        print(results.get('final_response', 'No response generated'))
        
        print("\n" + "-"*80)
        print("📈 AGENT STATUS")
        print("-"*80)
        
        for agent_type, response in results.get('agent_responses', {}).items():
            status = response.get('status', 'unknown')
            exec_time = response.get('execution_time')
            
            status_icon = "✅" if status == "success" else "⚠️" if status == "warning" else "❌"
            time_str = f"({exec_time:.2f}s)" if exec_time else ""
            
            print(f"{status_icon} {agent_type}: {status.upper()} {time_str}")
        
        print("\n" + "="*80)
    
    @staticmethod
    def save_json(results: Dict, filename: Optional[str] = None) -> str:
        """Save results as JSON"""
        if not filename:
            filename = f"agent_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        logger.info(f"💾 Report saved: {filename}")
        return filename


class InteractiveCLI:
    """Interactive command-line interface"""
    
    def __init__(self):
        self.main_agent = None
        self.running = False
    
    def start(self):
        """Start the CLI"""
        self._print_banner()
        
        # Validate API keys
        if not validate_api_keys():
            print("\n⚠️  Warning: Some API keys are missing.")
            print("Set them in environment variables or Config class.\n")
        
        # Initialize
        print("🔄 Initializing AI agent system...")
        try:
            self.main_agent = MainAgent()
            print("✅ System ready!\n")
        except Exception as e:
            print(f"❌ Initialization failed: {e}")
            return
        
        self.running = True
        self._main_loop()
    
    def _print_banner(self):
        """Print banner"""
        print("""
╔════════════════════════════════════════════════════════════════════════════╗
║           MULTI-AGENT AI MARKET INTELLIGENCE SYSTEM v2.1.0 (FIXED)         ║
╚════════════════════════════════════════════════════════════════════════════╝

Available Agents:
  🔍 Market Research - Industry analysis & insights
  📰 News Fetch      - Latest news & sentiment
  📈 Stock Data      - Stock quotes & analysis

Commands:
  • Enter your query to start
  • 'examples' - See example queries
  • 'help' - Show help
  • 'quit' - Exit
""")
    
    def _main_loop(self):
        """Main loop"""
        while self.running:
            try:
                query = input("\n💬 Query: ").strip()
                
                if not query:
                    continue
                
                query_lower = query.lower()
                
                if query_lower in ['quit', 'exit', 'q']:
                    print("\n👋 Goodbye!")
                    break
                elif query_lower == 'help':
                    self._show_help()
                elif query_lower == 'examples':
                    self._show_examples()
                elif query_lower == 'status':
                    self._show_status()
                else:
                    self._process_query(query)
                    
            except KeyboardInterrupt:
                print("\n\n⚠️  Interrupted")
                break
            except Exception as e:
                logger.error(f"Error: {e}")
                print(f"❌ Error: {e}")
    
    def _process_query(self, query: str):
        """Process query"""
        print("\n🚀 Processing...\n")
        
        try:
            results = self.main_agent.process_query(query)
            ReportGenerator.print_summary(results)
            
            save = input("\n💾 Save report? (y/n): ").strip().lower()
            if save == 'y':
                filename = ReportGenerator.save_json(results)
                print(f"✅ Saved: {filename}")
            
        except Exception as e:
            logger.error(f"Query error: {e}")
            print(f"\n❌ Error: {e}")
    
    def _show_help(self):
        """Show help"""
        print("""
HELP
────────────────────────────────────────────────────────────────────────────

USAGE:
  Type your query and press Enter. The system will automatically select
  the appropriate agents based on your query.

COMMANDS:
  help      - Show this help
  examples  - Show example queries
  status    - Show system status
  quit/exit - Exit the system

QUERY TYPES:
  📊 Market Analysis: "Analyze the EV market"
  📰 News Queries:    "Latest Tesla news"
  📈 Stock Data:      "AAPL stock price"
  🔄 Combined:        "Tesla stock and news"
""")
    
    def _show_examples(self):
        """Show examples"""
        print("""
EXAMPLE QUERIES
────────────────────────────────────────────────────────────────────────────

MARKET RESEARCH:
  • "Analyze the electric vehicle market"
  • "SWOT analysis for renewable energy"
  • "Competitive landscape of AI industry"

NEWS & UPDATES:
  • "Latest AI news"
  • "Recent crypto market updates"
  • "Tesla news today"

STOCK ANALYSIS:
  • "AAPL stock price"
  • "Analyze TSLA stock"
  • "Microsoft stock data"

COMBINED:
  • "Tesla stock price and latest news"
  • "NVDA stock with market analysis"
  • "Apple stock and company news"
""")
    
    def _show_status(self):
        """Show status"""
        print("""
SYSTEM STATUS
────────────────────────────────────────────────────────────────────────────

API Configuration:
  OpenAI:         """ + ("✅ Configured" if Config.OPENAI_API_KEY else "❌ Missing") + """
  NewsAPI:        """ + ("✅ Configured" if Config.NEWS_API_KEY else "❌ Missing") + """
  Alpha Vantage:  """ + ("✅ Configured" if Config.ALPHA_VANTAGE_KEY else "❌ Missing") + """

Libraries:
  openai:         """ + ("✅ Available" if OPENAI_AVAILABLE else "❌ Not installed") + """
  requests:       """ + ("✅ Available" if REQUESTS_AVAILABLE else "❌ Not installed") + """

Active Agents:
  🔍 Market Research Agent
  📰 News Fetch Agent
  📈 Stock Data Agent

Settings:
  Model:    """ + Config.DEFAULT_MODEL + """
  Cache:    """ + ("Enabled" if Config.CACHE_ENABLED else "Disabled") + """
  Cache TTL: """ + str(Config.CACHE_TTL) + """s
""")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main entry point"""
    try:
        cli = InteractiveCLI()
        cli.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"\n❌ Fatal error: {e}")


if __name__ == "__main__":
    main()