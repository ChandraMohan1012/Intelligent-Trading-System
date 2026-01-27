"""
Enhanced AI Trading System with Sentiment Analysis and LSTM Predictions
Integrates real-time sentiment and deep learning for improved accuracy
"""

import asyncio
import sys
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import numpy as np
from loguru import logger

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.trading_system.data.alpaca_connector import AlpacaConnector
from src.trading_system.data.angel_one_connector import AngelOneConnector
from src.trading_system.data.free_data_manager import FreeDataManager
from src.trading_system.execution.risk_manager import RiskManager, RiskLimits
from src.trading_system.models.feature_engineering import FeatureEngineer
from src.trading_system.analytics.performance_tracker import PerformanceTracker
from src.trading_system.sentiment.sentiment_analyzer import SentimentAnalyzer
from src.trading_system.models.model_validator import ModelValidator

# Optional LSTM support
try:
    from src.trading_system.models.deep_learning.lstm_predictor import LSTMPricePredictor
    LSTM_AVAILABLE = True
    logger.info("✅ LSTM predictor available")
except Exception as e:
    LSTM_AVAILABLE = False
    logger.warning(f"⚠️ LSTM predictor not available: {e}")


class EnhancedAITrader:
    """
    Enhanced AI Trading System with:
    - Real-time sentiment analysis from NewsAPI
    - Optional LSTM price predictions
    - Validated ML models (XGBoost/LightGBM)
    - Multi-signal confidence scoring
    """
    
    def __init__(
        self,
        use_sentiment: bool = True,
        use_lstm: bool = False,
        sentiment_weight: float = 0.25,
        lstm_weight: float = 0.15,
        technical_weight: float = 0.60
    ):
        """
        Initialize Enhanced AI Trader
        
        Args:
            use_sentiment: Enable sentiment analysis
            use_lstm: Enable LSTM predictions (requires torch)
            sentiment_weight: Weight for sentiment signals (0-1)
            lstm_weight: Weight for LSTM predictions (0-1)
            technical_weight: Weight for technical analysis (0-1)
        """
        logger.info("🚀 Initializing Enhanced AI Trader")
        
        # Validate weights
        total_weight = sentiment_weight + lstm_weight + technical_weight
        if abs(total_weight - 1.0) > 0.01:
            logger.warning(f"Weights don't sum to 1.0 ({total_weight}), normalizing...")
            sentiment_weight /= total_weight
            lstm_weight /= total_weight
            technical_weight /= total_weight
        
        self.use_sentiment = use_sentiment
        self.use_lstm = use_lstm and LSTM_AVAILABLE
        self.sentiment_weight = sentiment_weight
        self.lstm_weight = lstm_weight
        self.technical_weight = technical_weight
        
        # Load environment variables
        from dotenv import load_dotenv
        import os
        load_dotenv()
        
        # Initialize components
        self.alpaca = AlpacaConnector()
        self.angel_one = AngelOneConnector()
        
        # Initialize real-time data manager with Twelve Data + Finnhub + Alpaca
        finnhub_key = os.getenv('FINNHUB_API_KEY')
        twelve_data_key = os.getenv('TWELVE_DATA_API_KEY')
        self.data_manager = FreeDataManager(
            finnhub_key=finnhub_key,
            twelve_data_key=twelve_data_key
        )
        logger.info("✅ Real-time data manager initialized (Twelve Data + Finnhub + Alpaca)")
        
        self.risk_manager = RiskManager()
        self.feature_engineer = FeatureEngineer()
        self.performance_tracker = PerformanceTracker()
        
        # Initialize sentiment analyzer
        if self.use_sentiment:
            # Load API key from environment
            from dotenv import load_dotenv
            import os
            load_dotenv()
            api_key = os.getenv('NEWS_API_KEY')
            
            self.sentiment_analyzer = SentimentAnalyzer(news_api_key=api_key)
            logger.info(f"✅ Sentiment analysis enabled (weight: {sentiment_weight:.2%})")
        else:
            self.sentiment_analyzer = None
            logger.info("⚠️ Sentiment analysis disabled")
        
        # Initialize LSTM predictor
        if self.use_lstm:
            try:
                self.lstm_predictor = LSTMPricePredictor(sequence_length=60)
                logger.info(f"✅ LSTM predictions enabled (weight: {lstm_weight:.2%})")
            except Exception as e:
                logger.error(f"Failed to initialize LSTM: {e}")
                self.lstm_predictor = None
                self.use_lstm = False
        else:
            self.lstm_predictor = None
            logger.info("⚠️ LSTM predictions disabled")
        
        # Trading state
        self.is_running = False
        self.positions: Dict[str, Any] = {}
        self.watchlist = self._get_default_watchlist()
        
        logger.info(f"📊 Weights - Technical: {technical_weight:.2%}, "
                   f"Sentiment: {sentiment_weight:.2%}, LSTM: {lstm_weight:.2%}")
    
    def _get_default_watchlist(self) -> Dict[str, List[str]]:
        """Get default watchlist for both markets"""
        return {
            'US': ['AAPL', 'GOOGL', 'MSFT', 'TSLA', 'NVDA', 'META', 'AMZN'],
            'INDIA': ['INFY', 'TCS', 'RELIANCE', 'HDFCBANK', 'ICICIBANK']
        }
    
    async def analyze_opportunity(
        self,
        symbol: str,
        market: str = 'US',
        lookback_days: int = 60
    ) -> Dict[str, Any]:
        """
        Comprehensive opportunity analysis with sentiment and LSTM
        
        Returns:
            Dictionary with:
            - signal: BUY/SELL/HOLD
            - confidence: 0-1 confidence score
            - technical_score: Technical analysis component
            - sentiment_score: Sentiment analysis component
            - lstm_score: LSTM prediction component
            - reasons: List of reasons for the signal
        """
        logger.info(f"🔍 Analyzing {symbol} ({market})")
        
        try:
            # Get historical data
            if market == 'US':
                data = await self._get_us_market_data(symbol, lookback_days)
            else:
                data = await self._get_indian_market_data(symbol, lookback_days)
            
            if data is None or len(data) < 30:
                logger.warning(f"Insufficient data for {symbol}")
                return self._create_hold_signal(symbol, "Insufficient data")
            
            # Component 1: Technical Analysis
            technical_result = await self._analyze_technical(data, symbol)
            
            # Component 2: Sentiment Analysis
            sentiment_result = await self._analyze_sentiment(symbol) if self.use_sentiment else None
            
            # Component 3: LSTM Predictions
            lstm_result = await self._analyze_lstm(data, symbol) if self.use_lstm else None
            
            # Combine signals with weighted scoring
            combined_signal = self._combine_signals(
                technical_result,
                sentiment_result,
                lstm_result,
                symbol
            )
            
            return combined_signal
            
        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {e}")
            return self._create_hold_signal(symbol, f"Analysis error: {e}")
    
    async def _analyze_technical(self, data: pd.DataFrame, symbol: str) -> Dict[str, Any]:
        """Perform technical analysis"""
        try:
            # Create technical features
            features_df = self.feature_engineer.create_technical_features(data)
            
            if features_df.empty:
                return {'score': 0.0, 'signal': 'HOLD', 'confidence': 0.0}
            
            # Get latest indicators
            latest = features_df.iloc[-1]
            
            # Technical scoring logic
            buy_signals = 0
            sell_signals = 0
            total_signals = 0
            
            # RSI signals
            if 'rsi' in latest:
                total_signals += 1
                if latest['rsi'] < 30:
                    buy_signals += 1
                elif latest['rsi'] > 70:
                    sell_signals += 1
            
            # MACD signals
            if 'macd' in latest and 'macd_signal' in latest:
                total_signals += 1
                if latest['macd'] > latest['macd_signal']:
                    buy_signals += 1
                else:
                    sell_signals += 1
            
            # Moving average signals
            if 'close' in latest and 'sma_20' in latest:
                total_signals += 1
                if latest['close'] > latest['sma_20']:
                    buy_signals += 1
                else:
                    sell_signals += 1
            
            # Calculate technical score (-1 to +1)
            if total_signals > 0:
                score = (buy_signals - sell_signals) / total_signals
            else:
                score = 0.0
            
            # Determine signal
            if score > 0.3:
                signal = 'BUY'
            elif score < -0.3:
                signal = 'SELL'
            else:
                signal = 'HOLD'
            
            confidence = min(abs(score), 1.0)
            
            logger.info(f"📊 {symbol} Technical: {signal} (score: {score:.3f}, confidence: {confidence:.3f})")
            
            return {
                'score': score,
                'signal': signal,
                'confidence': confidence,
                'buy_signals': buy_signals,
                'sell_signals': sell_signals,
                'indicators': {
                    'rsi': latest.get('rsi', None),
                    'macd': latest.get('macd', None),
                    'close': latest.get('close', None)
                }
            }
            
        except Exception as e:
            logger.error(f"Technical analysis error for {symbol}: {e}")
            return {'score': 0.0, 'signal': 'HOLD', 'confidence': 0.0}
    
    async def _analyze_sentiment(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Perform sentiment analysis"""
        if not self.sentiment_analyzer:
            return None
        
        try:
            # Get sentiment data
            sentiment_data = await self.sentiment_analyzer.get_news_sentiment(symbol)
            
            if not sentiment_data:
                logger.warning(f"No sentiment data for {symbol}")
                return {'score': 0.0, 'signal': 'HOLD', 'confidence': 0.0}
            
            # Extract sentiment score (-1 to +1)
            score = sentiment_data.get('sentiment_score', 0.0)
            confidence = sentiment_data.get('confidence', 0.0)
            
            # Determine signal
            if score > 0.3 and confidence > 0.6:
                signal = 'BUY'
            elif score < -0.3 and confidence > 0.6:
                signal = 'SELL'
            else:
                signal = 'HOLD'
            
            logger.info(f"📰 {symbol} Sentiment: {signal} "
                       f"(score: {score:.3f}, confidence: {confidence:.3f})")
            
            return {
                'score': score,
                'signal': signal,
                'confidence': confidence,
                'article_count': sentiment_data.get('article_count', 0),
                'sentiment_label': sentiment_data.get('sentiment_label', 'Neutral')
            }
            
        except Exception as e:
            logger.error(f"Sentiment analysis error for {symbol}: {e}")
            return {'score': 0.0, 'signal': 'HOLD', 'confidence': 0.0}
    
    async def _analyze_lstm(self, data: pd.DataFrame, symbol: str) -> Optional[Dict[str, Any]]:
        """Perform LSTM price prediction"""
        if not self.lstm_predictor or not self.use_lstm:
            return None
        
        try:
            # Need sufficient data for LSTM
            if len(data) < self.lstm_predictor.sequence_length + 10:
                logger.warning(f"Insufficient data for LSTM prediction on {symbol}")
                return {'score': 0.0, 'signal': 'HOLD', 'confidence': 0.0}
            
            # Get recent prices
            prices = data['close'].values
            
            # Predict next price
            prediction = self.lstm_predictor.predict_next(prices)
            current_price = prices[-1]
            
            # Calculate expected return
            expected_return = (prediction - current_price) / current_price
            
            # Determine signal based on expected return
            if expected_return > 0.02:  # 2% gain predicted
                signal = 'BUY'
                score = min(expected_return * 10, 1.0)  # Scale to 0-1
            elif expected_return < -0.02:  # 2% loss predicted
                signal = 'SELL'
                score = max(expected_return * 10, -1.0)  # Scale to -1-0
            else:
                signal = 'HOLD'
                score = 0.0
            
            confidence = min(abs(expected_return) * 10, 1.0)
            
            logger.info(f"🧠 {symbol} LSTM: {signal} "
                       f"(predicted: ${prediction:.2f}, current: ${current_price:.2f}, "
                       f"return: {expected_return:.2%})")
            
            return {
                'score': score,
                'signal': signal,
                'confidence': confidence,
                'prediction': prediction,
                'current_price': current_price,
                'expected_return': expected_return
            }
            
        except Exception as e:
            logger.error(f"LSTM prediction error for {symbol}: {e}")
            return {'score': 0.0, 'signal': 'HOLD', 'confidence': 0.0}
    
    def _combine_signals(
        self,
        technical: Dict[str, Any],
        sentiment: Optional[Dict[str, Any]],
        lstm: Optional[Dict[str, Any]],
        symbol: str
    ) -> Dict[str, Any]:
        """Combine all signals with weighted scoring"""
        
        # Calculate weighted score
        total_score = 0.0
        total_weight = 0.0
        reasons = []
        
        # Technical component
        if technical:
            tech_score = technical.get('score', 0.0) * technical.get('confidence', 0.0)
            total_score += tech_score * self.technical_weight
            total_weight += self.technical_weight
            reasons.append(f"Technical: {technical.get('signal')} ({tech_score:.3f})")
        
        # Sentiment component
        if sentiment and self.use_sentiment:
            sent_score = sentiment.get('score', 0.0) * sentiment.get('confidence', 0.0)
            total_score += sent_score * self.sentiment_weight
            total_weight += self.sentiment_weight
            reasons.append(f"Sentiment: {sentiment.get('signal')} ({sent_score:.3f})")
        
        # LSTM component
        if lstm and self.use_lstm:
            lstm_score = lstm.get('score', 0.0) * lstm.get('confidence', 0.0)
            total_score += lstm_score * self.lstm_weight
            total_weight += self.lstm_weight
            reasons.append(f"LSTM: {lstm.get('signal')} ({lstm_score:.3f})")
        
        # Normalize score
        if total_weight > 0:
            final_score = total_score / total_weight
        else:
            final_score = 0.0
        
        # Determine final signal with stricter thresholds for buy/sell
        if final_score > 0.4:
            final_signal = 'BUY'
        elif final_score < -0.4:
            final_signal = 'SELL'
        else:
            final_signal = 'HOLD'
        
        # Calculate overall confidence
        confidence = min(abs(final_score), 1.0)
        
        logger.info(f"✅ {symbol} COMBINED: {final_signal} "
                   f"(score: {final_score:.3f}, confidence: {confidence:.3f})")
        
        return {
            'symbol': symbol,
            'signal': final_signal,
            'confidence': confidence,
            'final_score': final_score,
            'technical': technical,
            'sentiment': sentiment,
            'lstm': lstm,
            'reasons': reasons,
            'timestamp': datetime.now().isoformat()
        }
    
    def _create_hold_signal(self, symbol: str, reason: str) -> Dict[str, Any]:
        """Create a HOLD signal with reason"""
        return {
            'symbol': symbol,
            'signal': 'HOLD',
            'confidence': 0.0,
            'final_score': 0.0,
            'reasons': [reason],
            'timestamp': datetime.now().isoformat()
        }
    
    async def _get_us_market_data(self, symbol: str, days: int) -> Optional[pd.DataFrame]:
        """Get US market data using FreeDataManager with multi-source fallback"""
        try:
            # Use FreeDataManager for comprehensive market data
            data = await self.data_manager.get_market_data_for_analysis(symbol, days=days)
            
            if data is None or data.empty:
                logger.warning(f"No data returned for {symbol}")
                return None
            
            # Reset index to make timestamp a column
            data = data.reset_index()
            
            # Rename timestamp to date for compatibility
            if 'timestamp' in data.columns:
                data.rename(columns={'timestamp': 'date'}, inplace=True)
            
            # Ensure lowercase column names
            data.columns = [col.lower() for col in data.columns]
            
            logger.info(f"✅ Fetched {len(data)} days of data for {symbol} (real-time + historical)")
            return data
            
        except Exception as e:
            logger.error(f"Error fetching US data for {symbol}: {e}")
            return None
    
    async def _get_indian_market_data(self, symbol: str, days: int) -> Optional[pd.DataFrame]:
        """Get Indian market data from Angel One"""
        try:
            # Use Angel One connector for historical data
            from_date = datetime.now() - timedelta(days=days)
            to_date = datetime.now()
            
            data = await self.angel_one.get_historical_data(
                symbol=symbol,
                exchange="NSE",
                timeframe="ONE_DAY",
                from_date=from_date,
                to_date=to_date
            )
            
            if data is None or data.empty:
                logger.warning(f"No data returned for {symbol}")
                return None
            
            # Reset index to make timestamp a column
            data = data.reset_index()
            
            # Rename timestamp to date for compatibility
            if 'timestamp' in data.columns:
                data.rename(columns={'timestamp': 'date'}, inplace=True)
            
            # Ensure lowercase column names
            data.columns = [col.lower() for col in data.columns]
            
            logger.info(f"✅ Fetched {len(data)} days of data for {symbol} from Angel One")
            return data
            
        except Exception as e:
            logger.error(f"Error fetching Indian data for {symbol}: {e}")
            return None
    
    async def scan_opportunities(self) -> List[Dict[str, Any]]:
        """Scan watchlist for trading opportunities"""
        logger.info("🔍 Scanning for opportunities...")
        
        opportunities = []
        
        # Scan US markets
        for symbol in self.watchlist['US']:
            result = await self.analyze_opportunity(symbol, 'US')
            if result['signal'] in ['BUY', 'SELL'] and result['confidence'] > 0.6:
                opportunities.append(result)
                logger.info(f"💡 Opportunity found: {symbol} - {result['signal']} "
                           f"(confidence: {result['confidence']:.2%})")
        
        # Scan Indian markets
        for symbol in self.watchlist['INDIA']:
            result = await self.analyze_opportunity(symbol, 'INDIA')
            if result['signal'] in ['BUY', 'SELL'] and result['confidence'] > 0.6:
                opportunities.append(result)
                logger.info(f"💡 Opportunity found: {symbol} - {result['signal']} "
                           f"(confidence: {result['confidence']:.2%})")
        
        # Sort by confidence
        opportunities.sort(key=lambda x: x['confidence'], reverse=True)
        
        logger.info(f"✅ Found {len(opportunities)} high-confidence opportunities")
        return opportunities
    
    async def run(self):
        """Main trading loop"""
        logger.info("🚀 Starting Enhanced AI Trader")
        self.is_running = True
        
        while self.is_running:
            try:
                # Scan for opportunities
                opportunities = await self.scan_opportunities()
                
                # Display top opportunities
                if opportunities:
                    logger.info("\n" + "="*80)
                    logger.info("TOP OPPORTUNITIES")
                    logger.info("="*80)
                    
                    for i, opp in enumerate(opportunities[:5], 1):
                        logger.info(f"\n{i}. {opp['symbol']} - {opp['signal']}")
                        logger.info(f"   Confidence: {opp['confidence']:.2%}")
                        logger.info(f"   Score: {opp['final_score']:.3f}")
                        logger.info(f"   Reasons: {', '.join(opp['reasons'])}")
                else:
                    logger.info("No high-confidence opportunities at this time")
                
                # Wait before next scan (every 5 minutes)
                logger.info("\n⏰ Waiting 5 minutes before next scan...")
                await asyncio.sleep(300)
                
            except KeyboardInterrupt:
                logger.info("🛑 Stopping trader...")
                self.is_running = False
                break
            except Exception as e:
                logger.error(f"Error in trading loop: {e}")
                await asyncio.sleep(60)


async def main():
    """Main entry point"""
    
    # Configuration
    USE_SENTIMENT = True  # Enable sentiment analysis
    USE_LSTM = False      # Enable LSTM (set to True if you have PyTorch installed)
    
    # Create enhanced trader
    trader = EnhancedAITrader(
        use_sentiment=USE_SENTIMENT,
        use_lstm=USE_LSTM,
        sentiment_weight=0.25,
        lstm_weight=0.15,
        technical_weight=0.60
    )
    
    # Test single symbol
    logger.info("\n" + "="*80)
    logger.info("TESTING SINGLE SYMBOL")
    logger.info("="*80)
    
    result = await trader.analyze_opportunity('AAPL', 'US')
    logger.info(f"\nAAPL Analysis:")
    logger.info(f"Signal: {result['signal']}")
    logger.info(f"Confidence: {result['confidence']:.2%}")
    logger.info(f"Score: {result['final_score']:.3f}")
    logger.info(f"Reasons: {', '.join(result['reasons'])}")
    
    # Run continuous scanning (uncomment to enable)
    # await trader.run()


if __name__ == "__main__":
    asyncio.run(main())
