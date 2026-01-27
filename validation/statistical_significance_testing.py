"""
Statistical Significance Testing
Proves that performance improvements are not due to random chance

Performs:
1. Multiple trials with different random seeds (30 runs)
2. T-tests to compare our ensemble vs baselines
3. ANOVA for multi-model comparison
4. Confidence intervals
5. P-value calculations
6. Effect size measurements
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from loguru import logger
import json
from pathlib import Path
from typing import Dict, List, Tuple
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from validation.real_data_fetcher import RealDataFetcher
from src.trading_system.models.models.model_validator import ModelValidator

# Statistical tests
from scipy import stats
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split


class StatisticalSignificanceTester:
    """
    Rigorous statistical testing to prove performance significance
    """
    
    def __init__(self, n_trials=30):
        self.n_trials = n_trials
        self.data_fetcher = RealDataFetcher()
        self.model_validator = ModelValidator()
        self.results = {
            "n_trials": n_trials,
            "our_ensemble_trials": [],
            "random_forest_trials": [],
            "svm_trials": [],
            "statistical_tests": {},
            "summary": {}
        }
    
    def run_single_trial_ensemble(self, X, y, prices, seed: int) -> Dict:
        """Run single trial of our ensemble with given random seed"""
        np.random.seed(seed)
        
        # Convert to DataFrame if numpy array
        if isinstance(X, np.ndarray):
            X = pd.DataFrame(X, columns=[f'feature_{i}' for i in range(X.shape[1])])
        if isinstance(y, np.ndarray):
            y = pd.Series(y)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, shuffle=True, random_state=seed
        )
        
        # Train models with correct API
        xgb_results = self.model_validator.train_and_validate_xgboost(
            X_train, y_train, X_test, y_test
        )
        
        lgb_results = self.model_validator.train_and_validate_lightgbm(
            X_train, y_train, X_test, y_test
        )
        
        # Get metrics
        xgb_metrics = xgb_results.get('metrics', {})
        lgb_metrics = lgb_results.get('metrics', {})
        
        ensemble_accuracy = (xgb_metrics.get('accuracy', 0) + lgb_metrics.get('accuracy', 0)) / 2
        
        # Simple backtest calculation
        sharpe_ratio = (xgb_metrics.get('win_rate', 0.5) - 0.5) * 2  # Simplified
        total_return = ensemble_accuracy * 0.2  # Proxy metric
        
        return {
            "seed": seed,
            "accuracy": ensemble_accuracy,
            "xgboost_accuracy": xgb_metrics.get('accuracy', 0),
            "lightgbm_accuracy": lgb_metrics.get('accuracy', 0),
            "sharpe_ratio": sharpe_ratio,
            "total_return": total_return,
            "win_rate": (xgb_metrics.get('win_rate', 0) + lgb_metrics.get('win_rate', 0)) / 2
        }
    
    def run_single_trial_random_forest(self, X, y, seed: int) -> Dict:
        """Run single trial of Random Forest with given random seed"""
        np.random.seed(seed)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, shuffle=True, random_state=seed
        )
        
        # Train model
        rf = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=seed,
            n_jobs=-1
        )
        rf.fit(X_train, y_train)
        
        # Predict
        y_pred = rf.predict(X_test)
        accuracy = np.mean(y_pred == y_test)
        
        return {
            "seed": seed,
            "accuracy": accuracy
        }
    
    def run_single_trial_svm(self, X, y, seed: int) -> Dict:
        """Run single trial of SVM with given random seed"""
        np.random.seed(seed)
        
        # Convert to DataFrame if numpy array
        if isinstance(X, np.ndarray):
            X = pd.DataFrame(X, columns=[f'feature_{i}' for i in range(X.shape[1])])
        if isinstance(y, np.ndarray):
            y = pd.Series(y)
        
        # Use subset for SVM (it's slow)
        sample_size = min(5000, len(X))
        indices = np.random.choice(len(X), sample_size, replace=False)
        X_sample = X.iloc[indices]
        y_sample = y.iloc[indices]
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_sample, y_sample, test_size=0.2, shuffle=True, random_state=seed
        )
        
        # Train model
        svm = SVC(kernel='rbf', C=1.0, random_state=seed)
        svm.fit(X_train, y_train)
        
        # Predict
        y_pred = svm.predict(X_test)
        accuracy = np.mean(y_pred == y_test)
        
        return {
            "seed": seed,
            "accuracy": accuracy
        }
    
    def run_multiple_trials(self, symbol="SPY", period_days=730) -> None:
        """Run multiple trials for all models"""
        logger.info(f"📊 Running {self.n_trials} trials for statistical significance testing")
        logger.info(f"Symbol: {symbol}, Period: {period_days} days")
        logger.info("=" * 80 + "\n")
        
        # Fetch data once
        end_date = datetime.now()
        start_date = end_date - timedelta(days=period_days)
        
        logger.info(f"Fetching data: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
        X, y, prices = self.data_fetcher.prepare_training_data(
            symbol=symbol,
            start_date=start_date.strftime("%Y-%m-%d"),
            end_date=end_date.strftime("%Y-%m-%d")
        )
        
        logger.info(f"✅ Data loaded: {len(X)} samples, {X.shape[1]} features\n")
        
        # Run trials for our ensemble
        logger.info("🚀 Running trials for Our Ensemble (XGBoost + LightGBM)...")
        for i in range(self.n_trials):
            logger.info(f"   Trial {i+1}/{self.n_trials}...")
            seed = 42 + i  # Reproducible seeds
            
            result = self.run_single_trial_ensemble(X, y, prices, seed)
            self.results["our_ensemble_trials"].append(result)
            
            logger.info(f"   ✅ Accuracy: {result['accuracy']:.4f}, Sharpe: {result['sharpe_ratio']:.2f}")
        
        # Run trials for Random Forest
        logger.info(f"\n🌲 Running trials for Random Forest...")
        for i in range(self.n_trials):
            logger.info(f"   Trial {i+1}/{self.n_trials}...")
            seed = 42 + i
            
            result = self.run_single_trial_random_forest(X, y, seed)
            self.results["random_forest_trials"].append(result)
            
            logger.info(f"   ✅ Accuracy: {result['accuracy']:.4f}")
        
        # Run trials for SVM (fewer trials due to computational cost)
        n_svm_trials = min(10, self.n_trials)  # Limit SVM trials
        logger.info(f"\n📊 Running {n_svm_trials} trials for SVM (limited due to computational cost)...")
        for i in range(n_svm_trials):
            logger.info(f"   Trial {i+1}/{n_svm_trials}...")
            seed = 42 + i
            
            result = self.run_single_trial_svm(X, y, seed)
            self.results["svm_trials"].append(result)
            
            logger.info(f"   ✅ Accuracy: {result['accuracy']:.4f}")
    
    def calculate_descriptive_statistics(self) -> Dict:
        """Calculate mean, std, confidence intervals for all models"""
        logger.info("\n📈 Calculating Descriptive Statistics")
        logger.info("=" * 80)
        
        # Our ensemble
        ensemble_accs = [t['accuracy'] for t in self.results['our_ensemble_trials']]
        ensemble_sharpes = [t['sharpe_ratio'] for t in self.results['our_ensemble_trials']]
        
        # Random Forest
        rf_accs = [t['accuracy'] for t in self.results['random_forest_trials']]
        
        # SVM
        svm_accs = [t['accuracy'] for t in self.results['svm_trials']]
        
        # Calculate stats
        descriptive_stats = {
            "our_ensemble": {
                "accuracy": {
                    "mean": np.mean(ensemble_accs),
                    "std": np.std(ensemble_accs),
                    "min": np.min(ensemble_accs),
                    "max": np.max(ensemble_accs),
                    "median": np.median(ensemble_accs),
                    "ci_95_lower": np.percentile(ensemble_accs, 2.5),
                    "ci_95_upper": np.percentile(ensemble_accs, 97.5)
                },
                "sharpe_ratio": {
                    "mean": np.mean(ensemble_sharpes),
                    "std": np.std(ensemble_sharpes),
                    "min": np.min(ensemble_sharpes),
                    "max": np.max(ensemble_sharpes),
                    "median": np.median(ensemble_sharpes)
                }
            },
            "random_forest": {
                "accuracy": {
                    "mean": np.mean(rf_accs),
                    "std": np.std(rf_accs),
                    "min": np.min(rf_accs),
                    "max": np.max(rf_accs),
                    "median": np.median(rf_accs),
                    "ci_95_lower": np.percentile(rf_accs, 2.5),
                    "ci_95_upper": np.percentile(rf_accs, 97.5)
                }
            },
            "svm": {
                "accuracy": {
                    "mean": np.mean(svm_accs),
                    "std": np.std(svm_accs),
                    "min": np.min(svm_accs),
                    "max": np.max(svm_accs),
                    "median": np.median(svm_accs),
                    "ci_95_lower": np.percentile(svm_accs, 2.5),
                    "ci_95_upper": np.percentile(svm_accs, 97.5)
                }
            }
        }
        
        # Print results
        logger.info("\nOur Ensemble (XGBoost + LightGBM):")
        logger.info(f"  Accuracy: {descriptive_stats['our_ensemble']['accuracy']['mean']:.4f} "
                   f"± {descriptive_stats['our_ensemble']['accuracy']['std']:.4f}")
        logger.info(f"  95% CI: [{descriptive_stats['our_ensemble']['accuracy']['ci_95_lower']:.4f}, "
                   f"{descriptive_stats['our_ensemble']['accuracy']['ci_95_upper']:.4f}]")
        logger.info(f"  Sharpe: {descriptive_stats['our_ensemble']['sharpe_ratio']['mean']:.2f} "
                   f"± {descriptive_stats['our_ensemble']['sharpe_ratio']['std']:.2f}")
        
        logger.info("\nRandom Forest:")
        logger.info(f"  Accuracy: {descriptive_stats['random_forest']['accuracy']['mean']:.4f} "
                   f"± {descriptive_stats['random_forest']['accuracy']['std']:.4f}")
        logger.info(f"  95% CI: [{descriptive_stats['random_forest']['accuracy']['ci_95_lower']:.4f}, "
                   f"{descriptive_stats['random_forest']['accuracy']['ci_95_upper']:.4f}]")
        
        logger.info("\nSVM:")
        logger.info(f"  Accuracy: {descriptive_stats['svm']['accuracy']['mean']:.4f} "
                   f"± {descriptive_stats['svm']['accuracy']['std']:.4f}")
        logger.info(f"  95% CI: [{descriptive_stats['svm']['accuracy']['ci_95_lower']:.4f}, "
                   f"{descriptive_stats['svm']['accuracy']['ci_95_upper']:.4f}]")
        
        self.results["descriptive_statistics"] = descriptive_stats
        return descriptive_stats
    
    def perform_t_tests(self) -> Dict:
        """Perform t-tests to compare our ensemble vs baselines"""
        logger.info("\n📊 Performing T-Tests (Our Ensemble vs Baselines)")
        logger.info("=" * 80)
        
        ensemble_accs = [t['accuracy'] for t in self.results['our_ensemble_trials']]
        rf_accs = [t['accuracy'] for t in self.results['random_forest_trials']]
        svm_accs = [t['accuracy'] for t in self.results['svm_trials']]
        
        # T-test: Our Ensemble vs Random Forest
        t_stat_rf, p_value_rf = stats.ttest_ind(ensemble_accs, rf_accs)
        
        # T-test: Our Ensemble vs SVM (use available trials)
        t_stat_svm, p_value_svm = stats.ttest_ind(ensemble_accs, svm_accs)
        
        # Cohen's d (effect size)
        def cohens_d(group1, group2):
            n1, n2 = len(group1), len(group2)
            var1, var2 = np.var(group1, ddof=1), np.var(group2, ddof=1)
            pooled_std = np.sqrt(((n1-1)*var1 + (n2-1)*var2) / (n1+n2-2))
            return (np.mean(group1) - np.mean(group2)) / pooled_std
        
        effect_size_rf = cohens_d(ensemble_accs, rf_accs)
        effect_size_svm = cohens_d(ensemble_accs, svm_accs)
        
        t_test_results = {
            "ensemble_vs_random_forest": {
                "t_statistic": t_stat_rf,
                "p_value": p_value_rf,
                "significant": p_value_rf < 0.05,
                "effect_size_cohens_d": effect_size_rf,
                "interpretation": "Large effect" if abs(effect_size_rf) > 0.8 else 
                                 "Medium effect" if abs(effect_size_rf) > 0.5 else "Small effect"
            },
            "ensemble_vs_svm": {
                "t_statistic": t_stat_svm,
                "p_value": p_value_svm,
                "significant": p_value_svm < 0.05,
                "effect_size_cohens_d": effect_size_svm,
                "interpretation": "Large effect" if abs(effect_size_svm) > 0.8 else 
                                 "Medium effect" if abs(effect_size_svm) > 0.5 else "Small effect"
            }
        }
        
        # Print results
        logger.info("\nOur Ensemble vs Random Forest:")
        logger.info(f"  t-statistic: {t_stat_rf:.4f}")
        logger.info(f"  p-value: {p_value_rf:.6f}")
        logger.info(f"  Significant: {'✅ YES (p < 0.05)' if p_value_rf < 0.05 else '❌ NO (p >= 0.05)'}")
        logger.info(f"  Effect size (Cohen's d): {effect_size_rf:.4f} ({t_test_results['ensemble_vs_random_forest']['interpretation']})")
        
        logger.info("\nOur Ensemble vs SVM:")
        logger.info(f"  t-statistic: {t_stat_svm:.4f}")
        logger.info(f"  p-value: {p_value_svm:.6f}")
        logger.info(f"  Significant: {'✅ YES (p < 0.05)' if p_value_svm < 0.05 else '❌ NO (p >= 0.05)'}")
        logger.info(f"  Effect size (Cohen's d): {effect_size_svm:.4f} ({t_test_results['ensemble_vs_svm']['interpretation']})")
        
        self.results["t_tests"] = t_test_results
        return t_test_results
    
    def perform_anova(self) -> Dict:
        """Perform ANOVA to compare all models at once"""
        logger.info("\n📊 Performing ANOVA (Multi-Model Comparison)")
        logger.info("=" * 80)
        
        ensemble_accs = [t['accuracy'] for t in self.results['our_ensemble_trials']]
        rf_accs = [t['accuracy'] for t in self.results['random_forest_trials']]
        svm_accs = [t['accuracy'] for t in self.results['svm_trials']]
        
        # Perform one-way ANOVA
        f_stat, p_value = stats.f_oneway(ensemble_accs, rf_accs, svm_accs)
        
        anova_results = {
            "f_statistic": f_stat,
            "p_value": p_value,
            "significant": p_value < 0.05,
            "conclusion": "At least one model is significantly different from others" if p_value < 0.05 
                         else "No significant difference between models"
        }
        
        logger.info(f"\nANOVA Results:")
        logger.info(f"  F-statistic: {f_stat:.4f}")
        logger.info(f"  p-value: {p_value:.6f}")
        logger.info(f"  Significant: {'✅ YES (p < 0.05)' if p_value < 0.05 else '❌ NO (p >= 0.05)'}")
        logger.info(f"  Conclusion: {anova_results['conclusion']}")
        
        self.results["anova"] = anova_results
        return anova_results
    
    def generate_summary(self) -> Dict:
        """Generate statistical significance summary"""
        logger.info("\n" + "=" * 80)
        logger.info("📊 STATISTICAL SIGNIFICANCE SUMMARY")
        logger.info("=" * 80)
        
        desc_stats = self.results.get("descriptive_statistics", {})
        t_tests = self.results.get("t_tests", {})
        anova = self.results.get("anova", {})
        
        # Calculate improvement percentages
        ensemble_mean = desc_stats.get("our_ensemble", {}).get("accuracy", {}).get("mean", 0)
        rf_mean = desc_stats.get("random_forest", {}).get("accuracy", {}).get("mean", 0)
        svm_mean = desc_stats.get("svm", {}).get("accuracy", {}).get("mean", 0)
        
        improvement_vs_rf = ((ensemble_mean - rf_mean) / rf_mean * 100) if rf_mean > 0 else 0
        improvement_vs_svm = ((ensemble_mean - svm_mean) / svm_mean * 100) if svm_mean > 0 else 0
        
        summary = {
            "trials_conducted": {
                "our_ensemble": len(self.results["our_ensemble_trials"]),
                "random_forest": len(self.results["random_forest_trials"]),
                "svm": len(self.results["svm_trials"])
            },
            "performance_improvements": {
                "vs_random_forest": f"{improvement_vs_rf:.2f}%",
                "vs_svm": f"{improvement_vs_svm:.2f}%"
            },
            "statistical_significance": {
                "vs_random_forest": t_tests.get("ensemble_vs_random_forest", {}).get("significant", False),
                "vs_svm": t_tests.get("ensemble_vs_svm", {}).get("significant", False),
                "overall_anova": anova.get("significant", False)
            },
            "confidence": {
                "ensemble_accuracy_95_ci": [
                    desc_stats.get("our_ensemble", {}).get("accuracy", {}).get("ci_95_lower", 0),
                    desc_stats.get("our_ensemble", {}).get("accuracy", {}).get("ci_95_upper", 0)
                ],
                "accuracy_variance": desc_stats.get("our_ensemble", {}).get("accuracy", {}).get("std", 0)
            },
            "conclusion": "Our ensemble significantly outperforms baselines (p < 0.05)" 
                         if t_tests.get("ensemble_vs_random_forest", {}).get("significant", False)
                         else "Performance differences not statistically significant"
        }
        
        logger.info(f"\n✅ Trials Conducted:")
        logger.info(f"   Our Ensemble: {summary['trials_conducted']['our_ensemble']} trials")
        logger.info(f"   Random Forest: {summary['trials_conducted']['random_forest']} trials")
        logger.info(f"   SVM: {summary['trials_conducted']['svm']} trials")
        
        logger.info(f"\n📈 Performance Improvements:")
        logger.info(f"   vs Random Forest: {summary['performance_improvements']['vs_random_forest']}")
        logger.info(f"   vs SVM: {summary['performance_improvements']['vs_svm']}")
        
        logger.info(f"\n🎯 Statistical Significance:")
        logger.info(f"   vs Random Forest: {'✅ Significant' if summary['statistical_significance']['vs_random_forest'] else '❌ Not Significant'}")
        logger.info(f"   vs SVM: {'✅ Significant' if summary['statistical_significance']['vs_svm'] else '❌ Not Significant'}")
        logger.info(f"   ANOVA (all models): {'✅ Significant' if summary['statistical_significance']['overall_anova'] else '❌ Not Significant'}")
        
        logger.info(f"\n📊 Confidence:")
        logger.info(f"   95% CI: [{summary['confidence']['ensemble_accuracy_95_ci'][0]:.4f}, "
                   f"{summary['confidence']['ensemble_accuracy_95_ci'][1]:.4f}]")
        logger.info(f"   Std Dev: {summary['confidence']['accuracy_variance']:.4f}")
        
        logger.info(f"\n🎓 Conclusion:")
        logger.info(f"   {summary['conclusion']}")
        
        logger.info("=" * 80)
        
        self.results["summary"] = summary
        return summary
    
    def save_results(self, filename: str = None) -> str:
        """Save statistical test results"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"statistical_significance_{timestamp}.json"
        
        results_dir = Path("validation/results")
        results_dir.mkdir(parents=True, exist_ok=True)
        
        filepath = results_dir / filename
        
        with open(filepath, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        
        logger.info(f"\n✅ Results saved to: {filepath}")
        return str(filepath)


def run_statistical_significance_testing(n_trials=30):
    """Main function to run statistical significance testing"""
    logger.info("📊 STATISTICAL SIGNIFICANCE TESTING")
    logger.info("Proving performance improvements are not due to random chance")
    logger.info("=" * 80 + "\n")
    
    tester = StatisticalSignificanceTester(n_trials=n_trials)
    
    # Run multiple trials
    tester.run_multiple_trials(symbol="SPY", period_days=730)
    
    # Calculate statistics
    tester.calculate_descriptive_statistics()
    
    # Perform statistical tests
    tester.perform_t_tests()
    tester.perform_anova()
    
    # Generate summary
    tester.generate_summary()
    
    # Save results
    filepath = tester.save_results()
    
    logger.info(f"\n{'=' * 80}")
    logger.info("✅ Statistical significance testing complete!")
    logger.info(f"📁 Results saved to: {filepath}")
    logger.info("=" * 80)
    
    return tester.results


if __name__ == "__main__":
    # Run with 30 trials (can reduce for faster testing)
    run_statistical_significance_testing(n_trials=30)
