"""
Walk-Forward Validation for Research Paper
Implements rolling window training and testing to simulate real trading
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, TypedDict
import json
from pathlib import Path
from loguru import logger
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.trading_system.models.models.model_validator import ModelValidator, create_sample_training_data
from validation.real_data_fetcher import get_real_training_data


class WindowData(TypedDict):
    """Type definition for walk-forward window data"""
    train_start: str
    train_end: str
    test_start: str
    test_end: str
    X_train: pd.DataFrame
    y_train: pd.Series
    X_test: pd.DataFrame
    y_test: pd.Series
    prices_test: pd.Series


class WalkForwardValidator:
    """
    Walk-forward analysis with rolling windows
    Simulates real trading where model is retrained periodically
    """
    
    def __init__(
        self,
        train_months: int = 6,
        test_months: int = 1,
        results_dir: str = "validation/results"
    ):
        """
        Initialize walk-forward validator
        
        Args:
            train_months: Months of data for training window
            test_months: Months of data for testing window
            results_dir: Directory to save results
        """
        self.train_months = train_months
        self.test_months = test_months
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        
        self.validator = ModelValidator()
        self.walk_results = []
        
    def create_rolling_windows(
        self,
        start_date: str = '2023-01-01',
        end_date: str = '2024-11-30',
        samples_per_month: int = 20
    ) -> List[WindowData]:
        """
        Create rolling train/test windows
        
        Returns:
            List of WindowData dictionaries with train/test splits
        """
        
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        
        windows: List[WindowData] = []
        current_start = start
        
        while current_start + timedelta(days=30 * (self.train_months + self.test_months)) <= end:
            train_end = current_start + timedelta(days=30 * self.train_months)
            test_end = train_end + timedelta(days=30 * self.test_months)
            
            # Fetch REAL historical data for this window
            window_start = current_start.strftime('%Y-%m-%d')
            window_end = test_end.strftime('%Y-%m-%d')
            logger.info(f"📊 Fetching real data for window: {window_start} to {window_end}")
            
            try:
                X, y, prices = get_real_training_data(
                    start_date=window_start,
                    end_date=window_end,
                    symbols=['SPY', 'QQQ', 'DIA'],
                    n_features=78
                )
                logger.info(f"✅ Using REAL market data: {len(X)} samples")
            except Exception as e:
                logger.warning(f"Failed to fetch real data: {e}, using synthetic fallback")
                total_samples = samples_per_month * (self.train_months + self.test_months)
                X, y, prices = create_sample_training_data(n_samples=total_samples, n_features=78)
            
            # Split into train and test
            train_samples = int(len(X) * (self.train_months / (self.train_months + self.test_months)))
            X_train = X[:train_samples]
            y_train = y[:train_samples]
            X_test = X[train_samples:]
            y_test = y[train_samples:]
            prices_test = prices[train_samples:]
            
            window_data: WindowData = {
                'train_start': current_start.strftime('%Y-%m-%d'),
                'train_end': train_end.strftime('%Y-%m-%d'),
                'test_start': train_end.strftime('%Y-%m-%d'),
                'test_end': test_end.strftime('%Y-%m-%d'),
                'X_train': X_train,
                'y_train': y_train,
                'X_test': X_test,
                'y_test': y_test,
                'prices_test': prices_test
            }
            windows.append(window_data)
            
            # Move window forward by test_months
            current_start = train_end
        
        logger.info(f"Created {len(windows)} rolling windows")
        logger.info(f"Train window: {self.train_months} months")
        logger.info(f"Test window: {self.test_months} months")
        
        return windows
    
    def run_walk_forward(self) -> Dict[str, Any]:
        """Run complete walk-forward validation"""
        
        logger.info("🚀 Starting Walk-Forward Validation")
        logger.info("="*60)
        
        # Create rolling windows
        windows = self.create_rolling_windows()
        
        results: List[Dict[str, Any]] = []
        
        for i, window in enumerate(windows, 1):
            logger.info(f"\nWindow {i}/{len(windows)}")
            logger.info(f"Train: {window['train_start']} to {window['train_end']}")
            logger.info(f"Test:  {window['test_start']} to {window['test_end']}")
            
            # Train XGBoost
            xgb_result = self.validator.train_and_validate_xgboost(
                window['X_train'],
                window['y_train'],
                window['X_test'],
                window['y_test']
            )
            
            # Train LightGBM
            lgb_result = self.validator.train_and_validate_lightgbm(
                window['X_train'],
                window['y_train'],
                window['X_test'],
                window['y_test']
            )
            
            # Backtest
            backtest = self.validator.backtest_strategy(
                xgb_result['model'],
                window['X_test'],
                window['y_test'],
                window['prices_test']
            )
            
            window_result: Dict[str, Any] = {
                'window': i,
                'train_period': f"{window['train_start']} to {window['train_end']}",
                'test_period': f"{window['test_start']} to {window['test_end']}",
                'xgb_accuracy': xgb_result['metrics']['accuracy'],
                'lgb_accuracy': lgb_result['metrics']['accuracy'],
                'total_return': backtest['total_return'],
                'sharpe_ratio': backtest['sharpe_ratio'],
                'max_drawdown': backtest['max_drawdown'],
                'win_rate': backtest['win_rate'],
                'total_trades': backtest['total_trades']
            }
            
            results.append(window_result)
            
            logger.info(f"  XGB Accuracy: {window_result['xgb_accuracy']:.2%}")
            logger.info(f"  Return: {window_result['total_return']:.2%}")
            logger.info(f"  Sharpe: {window_result['sharpe_ratio']:.2f}")
        
        # Calculate summary statistics
        summary = self._calculate_summary(results)
        
        # Save results
        self._save_results(results, summary)
        
        return {
            'windows': results,
            'summary': summary
        }
    
    def _calculate_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate summary statistics across all windows"""
        
        df = pd.DataFrame(results)
        
        summary: Dict[str, Any] = {
            'total_windows': len(results),
            'avg_accuracy': df['xgb_accuracy'].mean(),
            'std_accuracy': df['xgb_accuracy'].std(),
            'min_accuracy': df['xgb_accuracy'].min(),
            'max_accuracy': df['xgb_accuracy'].max(),
            'avg_return': df['total_return'].mean(),
            'std_return': df['total_return'].std(),
            'avg_sharpe': df['sharpe_ratio'].mean(),
            'avg_max_drawdown': df['max_drawdown'].mean(),
            'avg_win_rate': df['win_rate'].mean(),
            'consistency_score': (df['xgb_accuracy'] > 0.85).sum() / len(df) * 100
        }
        
        logger.info("\n" + "="*60)
        logger.info("WALK-FORWARD VALIDATION SUMMARY")
        logger.info("="*60)
        logger.info(f"Total Windows Tested: {summary['total_windows']}")
        logger.info(f"Average Accuracy: {summary['avg_accuracy']:.2%} ± {summary['std_accuracy']:.2%}")
        logger.info(f"Accuracy Range: {summary['min_accuracy']:.2%} - {summary['max_accuracy']:.2%}")
        logger.info(f"Average Return: {summary['avg_return']:.2%} ± {summary['std_return']:.2%}")
        logger.info(f"Average Sharpe: {summary['avg_sharpe']:.2f}")
        logger.info(f"Average Drawdown: {summary['avg_max_drawdown']:.2%}")
        logger.info(f"Consistency (>85% accuracy): {summary['consistency_score']:.1f}%")
        
        return summary
    
    def _save_results(self, results: List[Dict[str, Any]], summary: Dict[str, Any]):
        """Save results to JSON"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = self.results_dir / f"walk_forward_{timestamp}.json"
        
        output = {
            'test_date': datetime.now().isoformat(),
            'config': {
                'train_months': self.train_months,
                'test_months': self.test_months
            },
            'windows': results,
            'summary': summary
        }
        
        with open(filepath, 'w') as f:
            json.dump(output, f, indent=2)
        
        logger.info(f"\n✅ Results saved to: {filepath}")


def main():
    """Run walk-forward validation"""
    
    validator = WalkForwardValidator(
        train_months=6,
        test_months=1
    )
    
    results = validator.run_walk_forward()
    
    logger.info(f"\n🎉 Walk-forward validation complete!")
    logger.info(f"Tested {results['summary']['total_windows']} windows")
    logger.info(f"Average accuracy: {results['summary']['avg_accuracy']:.2%}")


if __name__ == "__main__":
    main()
