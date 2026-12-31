![Intelligent-Trading-System — Python research dashboard for comparing market signals, sentiment and model predictions across markets.](docs/project-cover.svg)

Compare market data, technical indicators and news sentiment in a Python dashboard. The project includes data connectors, feature engineering, model validation and a Dash interface for exploring trading signals.

# Intelligent Trading System\n\n[Portfolio case study](https://chandramohanr.pages.dev/projects/auto-trading/)\n\n## Explore the pipeline

| Stage | What to inspect |
| --- | --- |
| [Market data](src/trading_system/data/) | Compare the free data manager with the Alpaca, Angel One, Finnhub and Twelve Data connectors. |
| [Features and validation](src/trading_system/models/) | Trace how the system prepares inputs and evaluates models. |
| [Sentiment](src/trading_system/sentiment/) | See how the sentiment analyzer processes news. |
| [Dashboard](src/trading_system/dashboard/dash_trading_dashboard.py) | Follow the charts and callbacks in the Dash application. |

## Run locally

Use Python 3.11 and Git. These commands assume a Bash shell.

~~~bash
git clone https://github.com/ChandraMohan1012/Intelligent-Trading-System.git
cd Intelligent-Trading-System
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
~~~

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1`. Review [the environment template](.env.example) and configure only the providers you plan to use. Keep keys local and use paper trading credentials for evaluation.

~~~bash
python launch_dash_dashboard.py
~~~

Open http://localhost:8050. If a panel has no data, check the provider configuration and launcher output.

## Check a dashboard run

1. Select a market with available data and check the latest timestamp.
2. Compare the price history and signal over the same date range. Record missing data and the provider used.
3. Check the validation period before comparing models. Keep training data separate from the evaluation window.

The root-level launcher is specific to this checkout. Use the paths here even if you also work with the separate Auto-Trading repository.

## Development

Run `python -m pytest tests/` from the repository root. See [CI](.github/workflows/tests.yml), the [technical guide](docs/DOCUMENTATION.md), [technology choices](docs/TECH_STACK.md) and [contribution guidelines](CONTRIBUTING.md).

## Research

[IEEE IATMSI 2026 paper](https://doi.org/10.1109/IATMSI68868.2026.11465675) on cross-market signals using XGBoost and LightGBM ensembles.

This project is for research and education. Model outputs are not financial advice. Review the [risk management code](src/trading_system/execution/) before connecting any trading account.

[MIT License](LICENSE)
