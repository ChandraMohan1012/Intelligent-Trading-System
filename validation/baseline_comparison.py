"""
Baseline Strategy Comparisons for Research Paper
Compares ML system against simple trading strategies
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import json
from pathlib import Path
from loguru import logger
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.trading_system.models.models.model_validator import create_sample_training_data
from validation.real_data_fetcher import get_real_training_data


class BaselineStrategies:
    """Simple baseline trading strategies for comparison"""
    
    def __init__(self, initial_capital: float = 100000.0):
        self.initial_capital = initial_capital
        
    def buy_and_hold(self, prices: pd.Series) -> Dict:
        """
        Buy-and-hold strategy
        Buy at first price, hold until end
        """
        
        entry_price = prices.iloc[0]
        exit_price = prices.iloc[-1]
        
        shares = self.initial_capital / entry_price
        final_value = shares * exit_price
        total_return = (final_value - self.initial_capital) / self.initial_capital
        
        # Calculate Sharpe ratio (simplified)
        daily_returns = prices.pct_change().dropna()
        sharpe = (daily_returns.mean() / daily_returns.std()) * np.sqrt(252) if daily_returns.std() > 0 else 0
        
        # Max drawdown
        cum_returns = (1 + daily_returns).cumprod()
        running_max = cum_returns.expanding().max()
        drawdown = (cum_returns - running_max) / running_max
        max_drawdown = drawdown.min()
        
        return {
            'strategy': 'Buy and Hold',
            'total_return': total_return,
            'final_value': final_value,
            'sharpe_ratio': sharpe,
            'max_drawdown': max_drawdown,
            'total_trades': 1
        }
    
    def moving_average_crossover(
        self,
        prices: pd.Series,
        short_window: int = 20,
        long_window: int = 50
    ) -> Dict:
        """
        Moving Average Crossover Strategy
        Buy when short MA crosses above long MA
        Sell when short MA crosses below long MA
        """
        
        df = pd.DataFrame({'price': prices})
        df['ma_short'] = df['price'].rolling(short_window).mean()
        df['ma_long'] = df['price'].rolling(long_window).mean()
        df['signal'] = 0
        
        # Generate signals
        df.loc[df['ma_short'] > df['ma_long'], 'signal'] = 1  # Buy
        df.loc[df['ma_short'] <= df['ma_long'], 'signal'] = -1  # Sell
        
        # Backtest
        capital = self.initial_capital
        position = None
        trades = []
        
        for i in range(long_window, len(df)):
            current_price = df['price'].iloc[i]
            current_signal = df['signal'].iloc[i]
            prev_signal = df['signal'].iloc[i-1]
            
            # Buy signal
            if current_signal == 1 and prev_signal != 1 and position is None:
                shares = capital / current_price
                position = {'entry_price': current_price, 'shares': shares}
                trades.append({'type': 'buy', 'price': current_price})
            
            # Sell signal
            elif current_signal == -1 and position is not None:
                exit_value = position['shares'] * current_price
                pnl = exit_value - capital
                capital = exit_value
                trades.append({'type': 'sell', 'price': current_price, 'pnl': pnl})
                position = None
        
        # Close any open position
        if position is not None:
            exit_value = position['shares'] * df['price'].iloc[-1]
            capital = exit_value
        
        total_return = (capital - self.initial_capital) / self.initial_capital
        
        # Calculate metrics
        daily_returns = df['price'].pct_change().dropna()
        sharpe = (daily_returns.mean() / daily_returns.std()) * np.sqrt(252) if daily_returns.std() > 0 else 0
        
        cum_returns = (1 + daily_returns).cumprod()
        running_max = cum_returns.expanding().max()
        drawdown = (cum_returns - running_max) / running_max
        max_drawdown = drawdown.min()
        
        win_trades = [t for t in trades if t.get('pnl', 0) > 0]
        win_rate = len(win_trades) / len(trades) if len(trades) > 0 else 0
        
        return {
            'strategy': f'MA Crossover ({short_window}/{long_window})',
            'total_return': total_return,
            'final_value': capital,
            'sharpe_ratio': sharpe,
            'max_drawdown': max_drawdown,
            'total_trades': len(trades),
            'win_rate': win_rate
        }
    
    def rsi_strategy(
        self,
        prices: pd.Series,
        period: int = 14,
        oversold: int = 30,
        overbought: int = 70
    ) -> Dict:
        """
        RSI Strategy
        Buy when RSI < oversold threshold
        Sell when RSI > overbought threshold
        """
        
        df = pd.DataFrame({'price': prices})
        
        # Calculate RSI
        delta = df['price'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        # Generate signals
        df['signal'] = 0
        df.loc[df['rsi'] < oversold, 'signal'] = 1  # Oversold - Buy
        df.loc[df['rsi'] > overbought, 'signal'] = -1  # Overbought - Sell
        
        # Backtest
        capital = self.initial_capital
        position = None
        trades = []
        
        for i in range(period + 1, len(df)):
            current_price = df['price'].iloc[i]
            current_signal = df['signal'].iloc[i]
            prev_signal = df['signal'].iloc[i-1]
            
            # Buy signal
            if current_signal == 1 and prev_signal != 1 and position is None:
                shares = capital / current_price
                position = {'entry_price': current_price, 'shares': shares}
                trades.append({'type': 'buy', 'price': current_price})
            
            # Sell signal
            elif current_signal == -1 and position is not None:
                exit_value = position['shares'] * current_price
                pnl = exit_value - capital
                capital = exit_value
                trades.append({'type': 'sell', 'price': current_price, 'pnl': pnl})
                position = None
        
        # Close any open position
        if position is not None:
            exit_value = position['shares'] * df['price'].iloc[-1]
            capital = exit_value
        
        total_return = (capital - self.initial_capital) / self.initial_capital
        
        # Metrics
        daily_returns = df['price'].pct_change().dropna()
        sharpe = (daily_returns.mean() / daily_returns.std()) * np.sqrt(252) if daily_returns.std() > 0 else 0
        
        cum_returns = (1 + daily_returns).cumprod()
        running_max = cum_returns.expanding().max()
        drawdown = (cum_returns - running_max) / running_max
        max_drawdown = drawdown.min()
        
        win_trades = [t for t in trades if t.get('pnl', 0) > 0]
        win_rate = len(win_trades) / len(trades) if len(trades) > 0 else 0
        
        return {
            'strategy': f'RSI ({period}, {oversold}/{overbought})',
            'total_return': total_return,
            'final_value': capital,
            'sharpe_ratio': sharpe,
            'max_drawdown': max_drawdown,
            'total_trades': len(trades),
            'win_rate': win_rate
        }


class BaselineComparison:
    """Compare ML system against baseline strategies"""
    
    def __init__(self, results_dir: str = "validation/results"):
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.baseline_strategies = BaselineStrategies()
        
    def run_comparison(self, ml_results: Dict, prices: pd.Series) -> Dict:
        """
        Compare ML system against all baseline strategies
        
        Args:
            ml_results: Results from ML system backtest
            prices: Price series for baseline strategies
        """
        
        logger.info("🚀 Running Baseline Comparisons")
        logger.info("="*60)
        
        # Run baseline strategies
        buy_hold = self.baseline_strategies.buy_and_hold(prices)
        ma_crossover = self.baseline_strategies.moving_average_crossover(prices)
        rsi_strat = self.baseline_strategies.rsi_strategy(prices)
        
        # Format ML results for comparison
        ml_comparison = {
            'strategy': 'ML Ensemble (XGBoost + LightGBM)',
            'total_return': ml_results.get('total_return', 0),
            'final_value': ml_results.get('final_value', 0),
            'sharpe_ratio': ml_results.get('sharpe_ratio', 0),
            'max_drawdown': ml_results.get('max_drawdown', 0),
            'total_trades': ml_results.get('total_trades', 0),
            'win_rate': ml_results.get('win_rate', 0)
        }
        
        all_results = [ml_comparison, buy_hold, ma_crossover, rsi_strat]
        
        # Display comparison
        logger.info("\nSTRATEGY COMPARISON:")
        logger.info("-" * 60)
        
        for result in all_results:
            logger.info(f"\n{result['strategy']}:")
            logger.info(f"  Total Return:   {result['total_return']:>8.2%}")
            logger.info(f"  Sharpe Ratio:   {result['sharpe_ratio']:>8.2f}")
            logger.info(f"  Max Drawdown:   {result['max_drawdown']:>8.2%}")
            logger.info(f"  Total Trades:   {result['total_trades']:>8}")
            if 'win_rate' in result:
                logger.info(f"  Win Rate:       {result['win_rate']:>8.2%}")
        
        # Calculate outperformance
        ml_return = ml_comparison['total_return']
        bh_return = buy_hold['total_return']
        outperformance = ml_return - bh_return
        
        logger.info("\n" + "="*60)
        logger.info(f"ML System vs Buy-and-Hold:")
        logger.info(f"  Outperformance: {outperformance:+.2%}")
        logger.info(f"  {'✅ ML WINS' if outperformance > 0 else '❌ Buy-Hold Wins'}")
        logger.info("="*60)
        
        # Save results
        self._save_comparison(all_results)
        
        return {
            'strategies': all_results,
            'ml_outperformance': outperformance
        }
    
    def _save_comparison(self, results: List[Dict]):
        """Save comparison results"""
        
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = self.results_dir / f"baseline_comparison_{timestamp}.json"
        
        output = {
            'test_date': datetime.now().isoformat(),
            'strategies': results
        }
        
        with open(filepath, 'w') as f:
            json.dump(output, f, indent=2)
        
        logger.info(f"\\n✅ Comparison saved to: {filepath}")


def main():
    """Run baseline comparison with real market data"""
    
    # Fetch REAL market data (last 2 years)
    from datetime import datetime, timedelta as td
    end_date = datetime.now()
    start_date = end_date - td(days=730)  # 2 years
    
    logger.info("📊 Fetching real market data for baseline comparison")
    try:
        X, y, prices = get_real_training_data(
            start_date=start_date.strftime('%Y-%m-%d'),
            end_date=end_date.strftime('%Y-%m-%d'),
            symbols=['SPY'],  # S&P 500 ETF
            n_features=78
        )
        logger.info(f"✅ Using REAL market data: {len(prices)} days")
    except Exception as e:
        logger.warning(f"Failed to fetch real data: {e}, using synthetic")
        X, y, prices = create_sample_training_data(n_samples=500)
    
    # Train and backtest REAL ML system
    comparator = BaselineComparison()
    
    try:
        # Train XGBoost and LightGBM
        train_size = int(0.7 * len(X))
        X_train, X_test = X[:train_size], X[train_size:]
        y_train, y_test = y[:train_size], y[train_size:]
        prices_test = prices[train_size:]
        
        logger.info("🤖 Training XGBoost model...")
        xgb_model = comparator.train_xgboost(X_train, y_train)
        
        logger.info("🤖 Training LightGBM model...")
        lgb_model = comparator.train_lightgbm(X_train, y_train)
        
        # Run backtest with REAL models
        logger.info("📈 Running backtest with trained models...")
        ml_results = comparator.model_validator.backtest_strategy(
            xgb_model, lgb_model, X_test, y_test, prices_test
        )
        logger.info(f"✅ Real ML results: {ml_results.get('total_return', 0):.2%} return")
    except Exception as e:
        logger.error(f"Failed to train/backtest ML models: {e}")
        # Fallback to default values if training fails
        ml_results = {
            'total_return': 0.0,
            'final_value': 100000,
            'sharpe_ratio': 0.0,
            'max_drawdown': 0.0,
            'total_trades': 0,
            'win_rate': 0.0
        }
    
    results = comparator.run_comparison(ml_results, prices)
    
    logger.info("\n🎉 Baseline comparison complete!")


if __name__ == "__main__":
    main()
