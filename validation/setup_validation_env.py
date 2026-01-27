"""
Quick Setup Script for Validation Environment
Fixes numpy/pandas compatibility and installs validation dependencies
"""

import subprocess
import sys
from pathlib import Path

def run_command(cmd: str, description: str):
    """Run a command and report status"""
    print(f"\n{'='*60}")
    print(f"📦 {description}")
    print(f"{'='*60}")
    print(f"Command: {cmd}\n")
    
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"✅ {description} - SUCCESS")
        if result.stdout:
            print(result.stdout)
    else:
        print(f"❌ {description} - FAILED")
        if result.stderr:
            print(result.stderr)
    
    return result.returncode == 0

def main():
    """Setup validation environment"""
    
    print("🚀 Setting Up Validation Environment")
    print("="*60)
    
    # Step 1: Fix numpy/pandas compatibility
    print("\n⚠️  STEP 1: Fixing numpy/pandas compatibility issue...")
    
    if not run_command(
        "pip uninstall -y numpy pandas",
        "Uninstalling conflicting numpy/pandas"
    ):
        print("⚠️  Warning: Uninstall may have failed, continuing...")
    
    # Step 2: Install compatible versions
    if not run_command(
        "pip install numpy==1.26.4",
        "Installing numpy 1.26.4"
    ):
        print("❌ Failed to install numpy")
        return False
    
    if not run_command(
        "pip install pandas==2.1.4",
        "Installing pandas 2.1.4"
    ):
        print("❌ Failed to install pandas")
        return False
    
    # Step 3: Verify installation
    print("\n🔍 Verifying installation...")
    result = subprocess.run(
        [sys.executable, "-c", "import pandas; import numpy; print(f'pandas: {pandas.__version__}, numpy: {numpy.__version__}')"],
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        print("✅ Verification passed:")
        print(result.stdout)
    else:
        print("❌ Verification failed:")
        print(result.stderr)
        return False
    
    # Step 4: Install other validation dependencies
    print("\n📦 Installing additional dependencies...")
    
    dependencies = [
        "scikit-learn",
        "xgboost",
        "lightgbm",
        "loguru"
    ]
    
    for dep in dependencies:
        run_command(f"pip install --upgrade {dep}", f"Installing {dep}")
    
    print("\n" + "="*60)
    print("✅ VALIDATION ENVIRONMENT SETUP COMPLETE!")
    print("="*60)
    print("\nYou can now run:")
    print("  python validation/run_all_validations.py")
    print("\nOr individual validation scripts:")
    print("  python validation/extended_backtest.py")
    print("  python validation/walk_forward_validation.py")
    print("  python validation/baseline_comparison.py")
    print("  python validation/transaction_costs.py")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
