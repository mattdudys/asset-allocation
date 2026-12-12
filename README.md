# Asset Allocation

A Python tool for managing investment portfolio asset allocation. This tool helps track, analyze, and rebalance investment portfolios according to target asset allocations.

## Features

- Define hierarchical asset classes with target allocations
- Track current portfolio value and allocation percentages
- Invest excess cash according to target allocations
- Rebalance overweight/underweight positions
- Automatically fetch current market prices via Yahoo Finance
- Support for nested asset classes (e.g., US Equity, International Bonds)
- Uses bid/ask prices on `Holding` for buy/sell operations (falling back to market/close price when bid or ask is unavailable)

## Installation

```bash
# Clone the repository
git clone https://github.com/mattdudys/asset-allocation.git
cd asset-allocation

# Install in development mode
uv pip install -e .[dev]
```

## Usage

```bash
# Invest excess cash according to target allocations
asset-allocation invest path/to/config.yaml

# Sell overweight holdings and invest excess cash to rebalance portfolio
asset-allocation rebalance path/to/config.yaml

# Sell holdings from the most relatively overweight asset classes to reach cash target
asset-allocation divest path/to/config.yaml
```

## Configuration

The tool uses YAML for configuration. A sample configuration file:

```yaml
# Current and target cash values
cash_value: 5000.0
cash_target: 2000.0

# Current holdings (ticker: shares)
holdings:
  VTI: 100   # Vanguard Total US Stock Market ETF
  VXUS: 80   # Vanguard Total International Stock ETF
  BND: 70    # Vanguard Total US Bond Market ETF

# Asset class hierarchy with target weights
asset_classes:
  - name: Equity
    asset_classes:
      - name: US Equity
        target_weight: 0.40
        holdings: ["VTI"]
      - name: International Equity
        target_weight: 0.20
        holdings: ["VXUS"]
  - name: Fixed Income
    target_weight: 0.40
    holdings: ["BND"]
```

This example represents a classic three-fund portfolio following Bogleheads principles:
- 60% in equities (40% US, 20% international)
- 40% in bonds
- Each asset class represented by a single low-cost, broad-market ETF

## Development

```bash
# Run tests
uv run python -m unittest discover tests

# Run specific test files
uv run python -m unittest tests/test_portfolio.py

# Format code
uv run ruff format .
```

## How It Works

### Philosophical Approach

This tool implements "optimal lazy rebalancing" strategies based on several key principles:

1. **Avoid Selling in Taxable Accounts**: The primary `invest` command focuses on directing new cash to underweighted asset classes, minimizing tax events by avoiding sales when possible.

2. **Hierarchical Rebalancing**: Inspired by Larry Swedroe's multi-level approach (e.g., broad asset classes, geographic categories, and specific asset categories), the tool supports arbitrary nesting depth of composite and leaf asset classes.

3. **5/25 Rebalance Rule**: An asset class is considered out of balance if it deviates by an absolute 5% or a relative 25% from its target weight, a widely respected threshold popularized by Swedroe.

### Rebalancing Process

When investing excess cash or rebalancing:
1. The most underweight asset classes receive new investments first
2. When selling, the most overweight asset classes are sold first
3. Within each leaf asset class, buys always target the first configured holding, while sells process holdings in reverse configuration order (last configured holding first)

### Core Commands

- **invest**: Implements optimal lazy rebalancing by using new cash to buy underweighted assets
- **rebalance**: More aggressive approach that sells overweight positions and reinvests proceeds
- **divest**: Sells holdings from the most relatively overweight asset classes until the cash target is met (regardless of whether any asset class exceeds its 5/25 band)

## Inspiration

This tool is inspired by principles from:
- [Optimal Rebalancing](https://optimalrebalancing.info/) strategies for tax-efficient portfolio management
- [Bogleheads Wiki](https://www.bogleheads.org/wiki/Rebalancing) approaches to rebalancing methodologies
- Larry Swedroe's 5/25 rule and hierarchical rebalancing approach

## System Overview

`asset-allocation` is a single-package Python CLI and library (`src`-layout declared in `pyproject.toml`, console script `asset-allocation = "asset_allocation.cli:main"`). It loads YAML portfolio configurations, retrieves live or fake quotes, evaluates hierarchical asset classes against Larry Swedroe's 5/25 rebalance bands, and executes `invest`, `rebalance`, or `divest` workflows while recording `Transactions` and printing `PortfolioSnapshot` reports.

## Subdirectories & System Boundaries

- `src`: [src/README.md](./src/README.md) - Python `src`-layout container holding the installable `asset_allocation` package ([src/asset_allocation/README.md](./src/asset_allocation/README.md)).

## Global Invariants

- **Target Weight Normalization**: Portfolio leaf target weights must sum to `1.0` within `0.001` (`[portfolio.py:Portfolio._validate_target_weights]`), and every leaf target weight must be finite and within `(0.0, 1.0]` (`[asset_class.py:LeafAssetClass.__init__]`).
- **5/25 Rebalance Bands**: Every asset class computes its rebalance band as `min(0.05, target_weight * 0.25)` (`[asset_class.py:AssetClass.rebalance_band]`), flagging overweight (`actual_weight > max_target_weight`) and underweight (`actual_weight < min_target_weight`) only when `investable_value > 0`.
- **Order of Execution & Share Increments**: Composite classes buy most-underweight-first and sell most-overweight-first by `fractional_deviation`; leaf classes buy only their first configured holding (`children[0]`) in 1-share increments (`budget >= ask`) and sell in reverse holding preference order in `min(shares, 1.0)` increments (allowing a fractional final sale when `0 < shares < 1.0`) (`[asset_class.py:CompositeAssetClass]`, `[asset_class.py:LeafAssetClass]`, `[holding.py:Holding]`).
- **Positive Prices & Quote Validation**: `Holding` requires non-negative finite `shares` and positive finite `price`, `bid`, and `ask` (`[holding.py:Holding.__init__]`); live Yahoo Finance quote services (`YFinanceQuoteService` and `BatchYFinanceQuoteService`, when `Bid`/`Ask` columns are present) validate fetched spreads against a 5% threshold (`[price_validation.py:validate_prices]`), whereas `FakeQuoteService` performs no spread validation.

## Global Side Effects

- **Disk Reads**: `PortfolioLoader.load_from_file` reads YAML configuration files from disk.
- **Outbound Network Calls**: `BatchYFinanceQuoteService` (hardcoded by the CLI in `cli.py:main`) and `YFinanceQuoteService` (programmatic use only) query Yahoo Finance (`yfinance`) and cache responses in memory.
- **In-Memory Portfolio Mutation**: `invest_excess_cash`, `sell_overweight`, and `divest` mutate `Portfolio.cash_value`, `Holding.shares`, and `Transactions`.
- **Console Output & Warnings**: CLI commands print formatted snapshots and transaction summaries to stdout, and `validate_prices` emits `warnings.warn()` alerts on anomalous spreads.

## System Verification

- Run: `uv run python -m unittest discover tests`

## License

MIT