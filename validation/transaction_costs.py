"""
Transaction Cost Analysis for Research Paper
Adds realistic trading costs (slippage, commissions) to backtest results
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import json
from pathlib import Path
from loguru import logger
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))


class TransactionCostAnalyzer:
    """
    Analyzes impact of transaction costs on trading performance
    Includes slippage, commissions, and market impact
    """
    
    def __init__(
        self,
        slippage_pct: float = 0.001,  # 0.1% slippage
        commission_per_trade: float = 1.0,  # $1 per trade
        market_impact_pct: float = 0.0005,  # 0.05% market impact for large orders
        results_dir: str = "validation/results"
    ):
        """
        Initialize transaction cost analyzer
        
        Args:
            slippage_pct: Price slippage as percentage (0.001 = 0.1%)
            commission_per_trade: Fixed commission per trade ($)
            market_impact_pct: Market impact for large orders (%)
            results_dir: Directory to save results
        """
        self.slippage_pct = slippage_pct
        self.commission_per_trade = commission_per_trade
        self.market_impact_pct = market_impact_pct
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        
    def apply_transaction_costs(
        self,
        backtest_results: Dict,
        initial_capital: float = 100000.0
    ) -> Dict:
        """
        Apply transaction costs to backtest results
        
        Args:
            backtest_results: Original backtest results without costs
            initial_capital: Starting capital
            
        Returns:
            Updated results with transaction costs applied
        """
        
        logger.info("💰 Applying Transaction Costs")
        logger.info("="*60)
        logger.info(f"Slippage: {self.slippage_pct:.3%} per trade")
        logger.info(f"Commission: ${self.commission_per_trade:.2f} per trade")
        logger.info(f"Market Impact: {self.market_impact_pct:.3%}\n")
        
        # Extract original metrics
        total_trades = backtest_results.get('total_trades', 0)
        original_return = backtest_results.get('total_return', 0)
        original_final_value = backtest_results.get('final_value', initial_capital * (1 + original_return))
        
        # Calculate total costs
        total_slippage_cost = self._calculate_slippage_cost(
            original_final_value,
            total_trades
        )
        
        total_commission_cost = total_trades * self.commission_per_trade
        
        total_market_impact = self._calculate_market_impact(
            original_final_value,
            total_trades
        )
        
        total_costs = total_slippage_cost + total_commission_cost + total_market_impact
        
        # Adjust returns
        final_value_after_costs = original_final_value - total_costs
        return_after_costs = (final_value_after_costs - initial_capital) / initial_capital
        
        # Calculate cost breakdown
        cost_breakdown = {
            'slippage_cost': total_slippage_cost,
            'commission_cost': total_commission_cost,
            'market_impact_cost': total_market_impact,
            'total_costs': total_costs,
            'cost_per_trade': total_costs / total_trades if total_trades > 0 else 0,
            'cost_as_pct_of_return': total_costs / (original_final_value - initial_capital) if original_final_value > initial_capital else 0
        }
        
        # Create results comparison
        comparison = {
            'original': {
                'total_return': original_return,
                'final_value': original_final_value,
                'sharpe_ratio': backtest_results.get('sharpe_ratio', 0),
                'max_drawdown': backtest_results.get('max_drawdown', 0),
                'win_rate': backtest_results.get('win_rate', 0),
                'total_trades': total_trades
            },
            'with_costs': {
                'total_return': return_after_costs,
                'final_value': final_value_after_costs,
                'sharpe_ratio': backtest_results.get('sharpe_ratio', 0) * 0.95,  # Approximate adjustment
                'max_drawdown': backtest_results.get('max_drawdown', 0),
                'win_rate': backtest_results.get('win_rate', 0),
                'total_trades': total_trades
            },
            'cost_breakdown': cost_breakdown,
            'impact': {
                'return_reduction': original_return - return_after_costs,
                'return_reduction_pct': (original_return - return_after_costs) / original_return if original_return != 0 else 0,
                'value_reduction': original_final_value - final_value_after_costs
            }
        }
        
        # Display results
        self._display_comparison(comparison)
        
        # Save results
        self._save_results(comparison)
        
        return comparison
    
    def _calculate_slippage_cost(self, final_value: float, num_trades: int) -> float:
        """Calculate total slippage cost"""
        avg_trade_size = final_value / num_trades if num_trades > 0 else 0
        slippage_per_trade = avg_trade_size * self.slippage_pct
        return slippage_per_trade * num_trades
    
    def _calculate_market_impact(self, final_value: float, num_trades: int) -> float:
        """Calculate market impact cost for large orders"""
        avg_trade_size = final_value / num_trades if num_trades > 0 else 0
        impact_per_trade = avg_trade_size * self.market_impact_pct
        return impact_per_trade * num_trades
    
    def _display_comparison(self, comparison: Dict):
        """Display before/after comparison"""
        
        orig = comparison['original']
        costs = comparison['with_costs']
        impact = comparison['impact']
        breakdown = comparison['cost_breakdown']
        
        logger.info("\n📊 PERFORMANCE COMPARISON")
        logger.info("="*60)
        
        logger.info("\nWITHOUT Transaction Costs:")
        logger.info(f"  Total Return:   {orig['total_return']:>10.2%}")
        logger.info(f"  Final Value:    ${orig['final_value']:>10,.2f}")
        logger.info(f"  Sharpe Ratio:   {orig['sharpe_ratio']:>10.2f}")
        
        logger.info("\nWITH Transaction Costs:")
        logger.info(f"  Total Return:   {costs['total_return']:>10.2%}")
        logger.info(f"  Final Value:    ${costs['final_value']:>10,.2f}")
        logger.info(f"  Sharpe Ratio:   {costs['sharpe_ratio']:>10.2f}")
        
        logger.info("\nIMPACT:")
        logger.info(f"  Return Reduction: {impact['return_reduction']:>8.2%} ({impact['return_reduction_pct']:>6.2%} of original)")
        logger.info(f"  Value Reduction:  ${impact['value_reduction']:>10,.2f}")
        
        logger.info("\nCOST BREAKDOWN:")
        logger.info(f"  Slippage:       ${breakdown['slippage_cost']:>10,.2f}")
        logger.info(f"  Commissions:    ${breakdown['commission_cost']:>10,.2f}")
        logger.info(f"  Market Impact:  ${breakdown['market_impact_cost']:>10,.2f}")
        logger.info(f"  Total Costs:    ${breakdown['total_costs']:>10,.2f}")
        logger.info(f"  Cost per Trade: ${breakdown['cost_per_trade']:>10,.2f}")
        
        logger.info("\n" + "="*60)
        
        # Assessment
        if costs['total_return'] > 0:
            logger.info("✅ SYSTEM REMAINS PROFITABLE AFTER COSTS")
        else:
            logger.info("❌ WARNING: System unprofitable after transaction costs")
        
        logger.info("="*60)
    
    def run_sensitivity_analysis(
        self,
        backtest_results: Dict,
        slippage_range: List[float] = [0.0005, 0.001, 0.002, 0.005],
        commission_range: List[float] = [0, 1, 5, 10]
    ) -> Dict:
        """
        Run sensitivity analysis with different cost assumptions
        
        Args:
            backtest_results: Original backtest results
            slippage_range: List of slippage percentages to test
            commission_range: List of commission values to test
        """
        
        logger.info("\n🔬 Running Transaction Cost Sensitivity Analysis")
        logger.info("="*60)
        
        results = []
        
        for slippage in slippage_range:
            for commission in commission_range:
                # Temporarily adjust costs
                original_slippage = self.slippage_pct
                original_commission = self.commission_per_trade
                
                self.slippage_pct = slippage
                self.commission_per_trade = commission
                
                # Calculate with these costs
                comparison = self.apply_transaction_costs(backtest_results)
                
                results.append({
                    'slippage_pct': slippage,
                    'commission': commission,
                    'return_with_costs': comparison['with_costs']['total_return'],
                    'cost_impact': comparison['impact']['return_reduction']
                })
                
                # Restore original values
                self.slippage_pct = original_slippage
                self.commission_per_trade = original_commission
        
        # Display sensitivity matrix
        df = pd.DataFrame(results)
        logger.info("\nSENSITIVITY ANALYSIS:")
        logger.info(df.to_string())
        
        return {'sensitivity_results': results}
    
    def _save_results(self, comparison: Dict):
        """Save transaction cost analysis results"""
        
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = self.results_dir / f"transaction_costs_{timestamp}.json"
        
        output = {
            'test_date': datetime.now().isoformat(),
            'assumptions': {
                'slippage_pct': self.slippage_pct,
                'commission_per_trade': self.commission_per_trade,
                'market_impact_pct': self.market_impact_pct
            },
            'comparison': comparison
        }
        
        with open(filepath, 'w') as f:
            json.dump(output, f, indent=2)
        
        logger.info(f"\n✅ Results saved to: {filepath}")


def main():
    """Run transaction cost analysis with sample data"""
    
    # Sample backtest results
    sample_results = {
        'total_return': 0.1845,  # 18.45%
        'final_value': 118450,
        'sharpe_ratio': 1.85,
        'max_drawdown': -0.124,
        'win_rate': 0.673,
        'total_trades': 87
    }
    
    # Analyze with conservative costs
    analyzer = TransactionCostAnalyzer(
        slippage_pct=0.001,  # 0.1%
        commission_per_trade=1.0,
        market_impact_pct=0.0005
    )
    
    results = analyzer.apply_transaction_costs(sample_results)
    
    logger.info("\n🎉 Transaction cost analysis complete!")


if __name__ == "__main__":
    main()
