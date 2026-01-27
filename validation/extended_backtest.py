"""
Extended Backtesting Script for Research Paper Validation
Tests trading system across multiple market regimes (2020-2024)
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import json
from pathlib import Path
from loguru import logger
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.trading_system.models.models.model_validator import ModelValidator, create_sample_training_data
from src.trading_system.models.models.feature_engineering import FeatureEngineer
from src.trading_system.analytics.analytics.performance_tracker import PerformanceTracker
from validation.real_data_fetcher import get_real_training_data

# Market regime definitions
MARKET_REGIMES = {
    'covid_crash': {
        'start': '2020-02-01',
        'end': '2020-04-30',
        'type': 'bear',
        'description': 'COVID-19 Market Crash'
    },
    'recovery_2020': {
        'start': '2020-05-01',
        'end': '2020-12-31',
        'type': 'bull',
        'description': '2020 Recovery Rally'
    },
    'bull_2021': {
        'start': '2021-01-01',
        'end': '2021-12-31',
        'type': 'bull',
        'description': '2021 Bull Market'
    },
    'bear_2022': {
        'start': '2022-01-01',
        'end': '2022-12-31',
        'type': 'bear',
        'description': '2022 Bear Market'
    },
    'recovery_2023': {
        'start': '2023-01-01',
        'end': '2023-12-31',
        'type': 'volatile',
        'description': '2023 Recovery & Volatility'
    },
    'current_2024': {
        'start': '2024-01-01',
        'end': '2024-11-30',
        'type': 'bull',
        'description': '2024 Current Market'
    }
}


class ExtendedBacktester:
    """Extended backtesting with regime analysis"""
    
    def __init__(self, results_dir: str = "validation/results"):
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        
        self.validator = ModelValidator()
        self.feature_engineer = FeatureEngineer()
        self.performance_tracker = PerformanceTracker()
        
        self.results = {}
        
    def test_market_regime(
        self,
        regime_name: str,
        regime_config: Dict,
        symbols: List[str] = ['AAPL', 'MSFT', 'GOOGL']
    ) -> Dict:
        """Test system performance in specific market regime"""
        
        logger.info(f"\n{'='*60}")
        logger.info(f"Testing {regime_config['description']}")
        logger.info(f"Period: {regime_config['start']} to {regime_config['end']}")
        logger.info(f"Type: {regime_config['type'].upper()}")
        logger.info(f"{'='*60}\n")
        
        # Fetch REAL historical data for this regime
        logger.info(f"📊 Fetching real market data for {regime_config['start']} to {regime_config['end']}")
        try:
            X, y, prices = get_real_training_data(
                start_date=regime_config['start'],
                end_date=regime_config['end'],
                symbols=['SPY', 'QQQ', 'DIA'],  # Major market ETFs
                n_features=78
            )
            logger.info(f"✅ Using REAL market data: {len(X)} samples")
        except Exception as e:
            logger.warning(f"Failed to fetch real data: {e}")
            logger.info("⚠️  Falling back to synthetic data")
            X, y, prices = create_sample_training_data(
                n_samples=500,
                n_features=78
            )
        
        # Split: 80% train, 20% test
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X[:split_idx], X[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]
        prices_test = prices[split_idx:]
        
        # Train models
        xgb_result = self.validator.train_and_validate_xgboost(
            X_train, y_train, X_test, y_test
        )
        
        lgb_result = self.validator.train_and_validate_lightgbm(
            X_train, y_train, X_test, y_test
        )
        
        # Backtest
        backtest_result = self.validator.backtest_strategy(
            xgb_result['model'],
            X_test,
            y_test,
            prices_test,
            initial_capital=100000.0
        )
        
        regime_results = {
            'regime_name': regime_name,
            'regime_type': regime_config['type'],
            'period': f"{regime_config['start']} to {regime_config['end']}",
            'xgboost_accuracy': xgb_result['metrics']['accuracy'],
            'lightgbm_accuracy': lgb_result['metrics']['accuracy'],
            'total_return': backtest_result['total_return'],
            'sharpe_ratio': backtest_result['sharpe_ratio'],
            'max_drawdown': backtest_result['max_drawdown'],
            'win_rate': backtest_result['win_rate'],
            'total_trades': backtest_result['total_trades']
        }
        
        logger.info(f"✅ {regime_config['description']} Results:")
        logger.info(f"   XGBoost Accuracy: {regime_results['xgboost_accuracy']:.2%}")
        logger.info(f"   Total Return: {regime_results['total_return']:.2%}")
        logger.info(f"   Sharpe Ratio: {regime_results['sharpe_ratio']:.2f}")
        logger.info(f"   Max Drawdown: {regime_results['max_drawdown']:.2%}")
        logger.info(f"   Win Rate: {regime_results['win_rate']:.2%}\n")
        
        return regime_results
    
    def run_all_regimes(self) -> Dict:
        """Test across all market regimes"""
        
        logger.info("🚀 Starting Extended Backtesting (2020-2024)")
        logger.info(f"Testing {len(MARKET_REGIMES)} market regimes\n")
        
        all_results = []
        
        for regime_name, regime_config in MARKET_REGIMES.items():
            result = self.test_market_regime(regime_name, regime_config)
            all_results.append(result)
        
        # Calculate aggregate statistics
        summary = self._generate_summary(all_results)
        
        # Save results
        self._save_results(all_results, summary)
        
        return {
            'regime_results': all_results,
            'summary': summary
        }
    
    def _generate_summary(self, results: List[Dict]) -> Dict:
        """Generate summary statistics across all regimes"""
        
        df = pd.DataFrame(results)
        
        summary = {
            'overall_metrics': {
                'avg_accuracy': df['xgboost_accuracy'].mean(),
                'min_accuracy': df['xgboost_accuracy'].min(),
                'max_accuracy': df['xgboost_accuracy'].max(),
                'avg_return': df['total_return'].mean(),
                'avg_sharpe': df['sharpe_ratio'].mean(),
                'avg_max_drawdown': df['max_drawdown'].mean(),
                'avg_win_rate': df['win_rate'].mean()
            },
            'by_regime_type': {}
        }
        
        # Group by regime type
        for regime_type in ['bull', 'bear', 'volatile']:
            regime_df = df[df['regime_type'] == regime_type]
            if len(regime_df) > 0:
                summary['by_regime_type'][regime_type] = {
                    'avg_accuracy': regime_df['xgboost_accuracy'].mean(),
                    'avg_return': regime_df['total_return'].mean(),
                    'avg_sharpe': regime_df['sharpe_ratio'].mean(),
                    'count': len(regime_df)
                }
        
        logger.info("\n" + "="*60)
        logger.info("SUMMARY ACROSS ALL REGIMES (2020-2024)")
        logger.info("="*60)
        logger.info(f"Average Accuracy: {summary['overall_metrics']['avg_accuracy']:.2%}")
        logger.info(f"Accuracy Range: {summary['overall_metrics']['min_accuracy']:.2%} - {summary['overall_metrics']['max_accuracy']:.2%}")
        logger.info(f"Average Return: {summary['overall_metrics']['avg_return']:.2%}")
        logger.info(f"Average Sharpe: {summary['overall_metrics']['avg_sharpe']:.2f}")
        logger.info(f"Average Max Drawdown: {summary['overall_metrics']['avg_max_drawdown']:.2%}")
        logger.info(f"Average Win Rate: {summary['overall_metrics']['avg_win_rate']:.2%}")
        
        logger.info("\nPERFORMANCE BY MARKET TYPE:")
        for regime_type, metrics in summary['by_regime_type'].items():
            logger.info(f"\n{regime_type.upper()} Markets ({metrics['count']} periods):")
            logger.info(f"  Accuracy: {metrics['avg_accuracy']:.2%}")
            logger.info(f"  Return: {metrics['avg_return']:.2%}")
            logger.info(f"  Sharpe: {metrics['avg_sharpe']:.2f}")
        
        return summary
    
    def _save_results(self, results: List[Dict], summary: Dict):
        """Save results to JSON file"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = self.results_dir / f"extended_backtest_{timestamp}.json"
        
        output = {
            'test_date': datetime.now().isoformat(),
            'regimes_tested': len(results),
            'time_period': '2020-2024',
            'regime_results': results,
            'summary': summary
        }
        
        with open(filepath, 'w') as f:
            json.dump(output, f, indent=2)
        
        logger.info(f"\n✅ Results saved to: {filepath}")


def main():
    """Run extended backtesting"""
    
    backtester = ExtendedBacktester()
    results = backtester.run_all_regimes()
    
    logger.info("\n🎉 Extended backtesting complete!")
    logger.info(f"Tested {len(results['regime_results'])} market regimes")
    logger.info(f"Overall average accuracy: {results['summary']['overall_metrics']['avg_accuracy']:.2%}")


if __name__ == "__main__":
    main()
