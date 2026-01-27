"""
Quick Test - Validates Environment Setup
Run this before executing full validation suite
"""

import sys
from pathlib import Path

def test_imports():
    """Test all required imports"""
    
    print("🔍 Testing Imports...")
    print("="*60)
    
    imports_to_test = [
        ("pandas", "pandas"),
        ("numpy", "numpy"),
        ("loguru", "loguru"),
        ("sklearn", "scikit-learn"),
        ("xgboost", "xgboost"),
        ("lightgbm", "lightgbm")
    ]
    
    failed = []
    
    for module_name, display_name in imports_to_test:
        try:
            __import__(module_name)
            print(f"✅ {display_name}")
        except ImportError as e:
            print(f"❌ {display_name} - {str(e)}")
            failed.append(display_name)
    
    if failed:
        print(f"\n❌ Missing dependencies: {', '.join(failed)}")
        print("\nRun: python validation/setup_validation_env.py")
        return False
    
    print("\n✅ All imports successful!")
    return True

def test_validation_files():
    """Test validation script files exist"""
    
    print("\n🔍 Testing Validation Files...")
    print("="*60)
    
    validation_dir = Path(__file__).parent
    
    required_files = [
        "extended_backtest.py",
        "walk_forward_validation.py",
        "baseline_comparison.py",
        "transaction_costs.py",
        "run_all_validations.py"
    ]
    
    missing = []
    
    for filename in required_files:
        filepath = validation_dir / filename
        if filepath.exists():
            print(f"✅ {filename}")
        else:
            print(f"❌ {filename} - NOT FOUND")
            missing.append(filename)
    
    if missing:
        print(f"\n❌ Missing files: {', '.join(missing)}")
        return False
    
    print("\n✅ All validation files present!")
    return True

def test_model_validator():
    \"\"\"Test model validator can be imported\"\"\"
    
    print(\"\\n🔍 Testing Model Validator...\")
    print(\"=\"*60)
    
    try:
        sys.path.insert(0, str(Path(__file__).parent.parent))
        from src.trading_system.models.models.model_validator import ModelValidator, create_sample_training_data
        
        print(\"✅ ModelValidator imported successfully\")
        
        # Test sample data creation
        X, y, prices = create_sample_training_data(n_samples=10, n_features=5)
        print(f\"✅ Sample data generated: X={X.shape}, y={y.shape}, prices={prices.shape}\")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

def main():
    """Run all tests"""
    
    print("\n" + "="*60)
    print("🚀 VALIDATION ENVIRONMENT TEST")
    print("="*60)
    
    tests = [
        ("Import Test", test_imports),
        ("File Test", test_validation_files),
        ("Model Validator Test", test_model_validator)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ {test_name} crashed: {str(e)}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    
    all_passed = True
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "="*60)
    
    if all_passed:
        print("✅ ALL TESTS PASSED - Environment Ready!")
        print("\nNext step: Run validation suite")
        print("  python validation/run_all_validations.py")
        return True
    else:
        print("❌ SOME TESTS FAILED")
        print("\nFix issues:")
        print("  1. Run: python validation/setup_validation_env.py")
        print("  2. Check error messages above")
        print("  3. Re-run this test")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
