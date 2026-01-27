# Fix for Numpy/Pandas Compatibility Issue

## Problem
```
ValueError: numpy.dtype size changed, may indicate binary incompatibility
```

This error occurs when pandas was compiled against a different numpy version than currently installed.

## Solution

Run these commands to fix the issue:

```powershell
# Uninstall both packages
pip uninstall -y numpy pandas

# Reinstall numpy first (let it pick compatible version)
pip install numpy==1.26.4

# Then reinstall pandas
pip install pandas==2.1.4

# Or upgrade both to latest compatible versions
pip install --upgrade numpy pandas
```

## Alternative: Quick Fix

```powershell
# Force reinstall with --no-cache
pip install --force-reinstall --no-cache-dir numpy==1.26.4 pandas==2.1.4
```

## Verification

```powershell
python -c "import pandas; import numpy; print(f'pandas: {pandas.__version__}, numpy: {numpy.__version__}')"
```

Should output without errors.

## For Production

Update `requirements.txt` with compatible versions:
```
numpy==1.26.4
pandas==2.1.4
```
