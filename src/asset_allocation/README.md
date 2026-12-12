# asset_allocation

## Overview

Core Python package implementing hierarchical portfolio asset allocation, optimal lazy cash investment, overweight rebalancing, divestment, YAML configuration loading, Yahoo Finance quote retrieval, price validation, portfolio snapshotting, transaction logging, and the `asset-allocation` CLI.

## Interface

- **Package Exports**:
  - `[__init__.py:__all__]`: Re-exports `AssetClass`, `CompositeAssetClass`, `Holding`, `LeafAssetClass`, and `Portfolio`.
- **Portfolio & Asset Class Hierarchy**:
  - `[portfolio.py:Portfolio]`: Top-level portfolio container with attributes `cash_value`, `cash_target`, `investments`; `__init__(cash_value=0.0, cash_target=0.0, children=None)`; properties `value`, `excess_cash`, `investible_value`; methods `holding(ticker)`, `invest_excess_cash(transactions=None)`, `sell_overweight(transactions=None)`, `divest(transactions=None)`, `snapshot()`.
  - `[asset_class.py:AssetClass]`: Abstract base class with properties `name`, `value`, `children`, `rebalance_band`, `min_target_weight`, `max_target_weight`; abstract properties `holdings`, `target_weight`; methods `actual_weight(investable_value)`, `fractional_deviation(investable_value)`, `overweight(investable_value)`, `underweight(investable_value)`, `visit(visitor)`; abstract methods `buy(budget, investable_value)`, `sell(investable_value)`, `sell_overweight(investable_value)`.
  - `[asset_class.py:CompositeAssetClass]`: `AssetClass` subclass grouping child `AssetClass` instances (`__init__(name: str, children: list[AssetClass])`), implementing `holdings`, `target_weight`, `buy(budget, investable_value)`, `sell(investable_value)`, and `sell_overweight(investable_value)`.
  - `[asset_class.py:LeafAssetClass]`: `AssetClass` subclass holding securities (`__init__(name: str, target_weight: float, children: list[Holding])`), implementing `holdings`, `target_weight`, `buy(budget, investable_value)`, `sell(investable_value)`, and `sell_overweight(investable_value)`.
  - `[holding.py:Holding]`: Security position with attributes `ticker`, `shares`, `price`, `bid`, `ask`; `__init__(ticker, shares, price, bid=None, ask=None)`; classmethod `from_quote_service(ticker, shares, quote_service)`; properties `name`, `value`; methods `buy(budget)`, `sell()`, `visit(visitor)`.
- **Transactions, Snapshots & Visitor**:
  - `[transaction.py:BuySell]`: Enum with members `BUY = "BUY"` and `SELL = "SELL"`.
  - `[transaction.py:Transaction]`: Dataclass with fields `type`, `ticker`, `shares`, `price`, `amount`.
  - `[transaction.py:Transactions]`: Collection class with `__init__(transactions=None)`, `__iter__`, `__len__`, `__getitem__`, `append(transaction)`, properties `empty`, `total_amount`, `total_shares`, and methods `buys()`, `sells()`, `ticker(ticker)`, `to_dataframe()`.
  - `[visitor.py:Visitor]`: Abstract base class with abstract methods `visit_asset_class(asset_class)` and `visit_holding(holding)`.
  - `[snapshot.py:AssetClassSnapshot]`: Dataclass with fields `name`, `value`, `target_weight`, `actual_weight`, `fractional_deviation`, `underweight`, `overweight`.
  - `[snapshot.py:HoldingSnapshot]`: Dataclass with fields `name`, `value`, `shares`.
  - `[snapshot.py:PortfolioSnapshot]`: Dataclass with fields `cash`, `value`, `investible_value`, `excess_cash`, `asset_classes`, `holdings`.
  - `[snapshot.py:PortfolioSnapshotter]`: `Visitor` subclass with attribute `snapshot` and methods `visit_asset_class(asset_class)`, `visit_holding(holding)`.
- **Configuration Loading, Quote Services & Validation**:
  - `[portfolio_loader.py:PortfolioLoader]`: YAML portfolio loader with attribute `quote_service`, `__init__(quote_service=None)`, `load_from_file(config_file, cash_override=None) -> Portfolio`, and `load_from_string(yaml_string) -> Portfolio`.
  - `[quote_service.py:QuoteService]`: Abstract base class with abstract methods `get_price(ticker)`, `get_bid_price(ticker)`, `get_ask_price(ticker)`, and default no-op `cache(tickers)`.
  - `[quote_service.py:YFinanceQuoteService]`: Per-ticker `yfinance.Ticker` implementation of `QuoteService`.
  - `[quote_service.py:BatchYFinanceQuoteService]`: Batch `yfinance.download` implementation of `QuoteService`.
  - `[quote_service.py:FakeQuoteService]`: In-memory `QuoteService` implementation (`__init__(prices, bids=None, asks=None)`) for deterministic lookups and tests.
  - `[price_validation.py:MAX_SPREAD_PERCENTAGE]`: Constant `0.05` (5% maximum bid-ask spread threshold).
  - `[price_validation.py:validate_prices]`: Function `validate_prices(ticker, market_price, bid_price=None, ask_price=None) -> None`.
- **CLI Entry Point**:
  - `[cli.py:main]`: Console entry point (`asset-allocation`) accepting required subcommands `[cli.py:invest]`, `[cli.py:divest]`, and `[cli.py:rebalance]`, each requiring positional argument `[cli.py:config]` (YAML path).
  - `[cli.py:print_snapshot]`, `[cli.py:print_transactions]`, `[cli.py:invest_excess_cash]`, `[cli.py:divest_portfolio]`, `[cli.py:rebalance]`: Console workflow and formatting helpers.

## Invariants

- **Target Weight & Hierarchy Rules**:
  - `[portfolio.py:Portfolio.__init__]`: Requires a non-empty `children` sequence (raises `ValueError` otherwise), wraps it in `CompositeAssetClass("Total", children)`, and indexes holdings by ticker in `_holdings_by_ticker` (duplicate tickers across leaf classes silently overwrite earlier entries in `Portfolio.holding(ticker)`).
  - `[portfolio.py:Portfolio._validate_target_weights]`: Total portfolio target weight must satisfy `abs(self.investments.target_weight - 1.0) < 0.001` (raises `ValueError` otherwise).
  - `[portfolio.py:Portfolio.value]` and `[portfolio.py:Portfolio.investible_value]`: Compute `investments.value + cash_value` and `investments.value + excess_cash`, respectively; `[holding.py:Holding.value]` computes `shares * price` (using market `price`, not `bid`/`ask`).
  - `[asset_class.py:CompositeAssetClass.__init__]`: Requires at least one child asset class (raises `ValueError` if empty).
  - `[asset_class.py:LeafAssetClass.__init__]`: Requires `0.0 <= target_weight <= 1.0` and at least one holding (raises `ValueError` otherwise). Note: `target_weight == 0.0` is accepted at construction but raises `ZeroDivisionError` in `[asset_class.py:AssetClass.fractional_deviation]`.
- **Rebalancing & Ordering Rules**:
  - `[asset_class.py:AssetClass.actual_weight]` and `[asset_class.py:AssetClass.fractional_deviation]`: Require `investable_value > 0` (raise `ValueError` otherwise); `fractional_deviation` is `(actual_weight / target_weight) - 1`.
  - `[asset_class.py:AssetClass.rebalance_band]`: Enforces the 5/25 band rule as `min(0.05, self.target_weight * 0.25)`, with `min_target_weight = target_weight - rebalance_band` and `max_target_weight = target_weight + rebalance_band`.
  - `[asset_class.py:AssetClass.overweight]` and `[asset_class.py:AssetClass.underweight]`: Strictly compare `actual_weight(investable_value) > max_target_weight` and `< min_target_weight`.
  - `[asset_class.py:CompositeAssetClass.buy]`: Evaluates children in ascending `fractional_deviation` order (most underweight first) and returns the first non-`None` transaction.
  - `[asset_class.py:CompositeAssetClass.sell]` and `[asset_class.py:CompositeAssetClass.sell_overweight]`: Evaluate children in descending `fractional_deviation` order (most overweight first) and return the first non-`None` transaction.
  - `[asset_class.py:LeafAssetClass.buy]`: Only attempts to buy from the first (highest-preference) holding `self.children[0]`.
  - `[asset_class.py:LeafAssetClass.sell]`: Attempts to sell holdings in reverse preference order (`reversed(self.children)`); `[asset_class.py:LeafAssetClass.sell_overweight]` returns `None` unless `self.overweight(investable_value)` is `True`.
- **Share, Cash & Price Rules**:
  - `[holding.py:Holding.__init__]`: Requires `price > 0`, `bid > 0` (defaults to `price` if `None`), and `ask > 0` (defaults to `price` if `None`); raises `ValueError` otherwise. Does not reject negative `shares`.
  - `[holding.py:Holding.buy]`: Buys exactly 1 whole share at `self.ask` only when `budget >= self.ask`; returns `None` otherwise.
  - `[holding.py:Holding.sell]`: Sells `min(self.shares, 1.0)` shares at `self.bid`; returns `None` when `shares <= 0`.
  - `[portfolio.py:Portfolio.excess_cash]`: Returns `cash_value` if `cash_target is None`, otherwise `max(0, cash_value - cash_target)`.
  - `[portfolio.py:Portfolio.invest_excess_cash]`: Repeats buys while `self.excess_cash > 0` until `investments.buy` returns `None`.
  - `[portfolio.py:Portfolio.sell_overweight]`: Repeats sells until `investments.sell_overweight(self.investible_value)` returns `None`.
  - `[portfolio.py:Portfolio.divest]`: Captures `initial_investible_value` once before looping and sells while `self.cash_value < self.cash_target` until target is met or `investments.sell` returns `None`.
- **Loader, Quote & Validation Rules**:
  - `[portfolio_loader.py:PortfolioLoader.__init__]`: Defaults `quote_service` to `FakeQuoteService({})` when `quote_service` is `None`/falsy.
  - `[portfolio_loader.py:PortfolioLoader.load_from_file]`: Replaces `data["cash_value"]` with `cash_override` whenever `cash_override is not None`.
  - `[portfolio_loader.py:PortfolioLoader._load_from_data]` and `[portfolio_loader.py:PortfolioLoader._create_asset_class]`: Require `asset_classes` and `holdings` keys at top level and `name` on every asset class node (plus `target_weight` and `holdings` on leaf nodes); default `cash_value`, `cash_target`, and missing share counts to `0.0`; pass the union of tickers referenced in `asset_classes` and keys in top-level `holdings` to `quote_service.cache()`; construct `Holding(ticker, shares, price)` using `get_price` (so `bid` and `ask` default to `price`).
  - `[price_validation.py:validate_prices]`: Checks four anomalies without raising: `bid_price > ask_price`, `abs(ask_price - bid_price) / market_price > MAX_SPREAD_PERCENTAGE` (`0.05`), `bid_price > market_price`, and `ask_price < market_price` (assumes `market_price > 0`; does not guard against zero division if both bid and ask are supplied).
  - `[quote_service.py:YFinanceQuoteService._get_ticker_info]`: Requires `regularMarketPrice`, `bid`, and `ask` keys to exist as `float` values in the `yfinance` info dict; raises `ValueError` otherwise.
  - `[quote_service.py:BatchYFinanceQuoteService.cache]`: Raises `KeyError` if `yfinance.download` returns an empty DataFrame or any requested ticker is missing from `self._data.index`. Current quirk: checks `ticker in self._data` (columns) instead of `self._data.index` (rows), so subsequent calls re-download; `cache()` reads `Bid`/`Ask` columns via `.get()`, whereas `[quote_service.py:BatchYFinanceQuoteService.get_bid_price]` and `get_ask_price` index `self._data["Bid"]` / `self._data["Ask"]` directly (raising `KeyError` if absent).
  - `[quote_service.py:FakeQuoteService.get_price]`: Raises `KeyError` for unknown tickers; `get_bid_price` and `get_ask_price` fall back to `get_price(ticker)` when omitted. Does not invoke `validate_prices`.
  - `[cli.py:main]`: Requires one of `invest`, `divest`, or `rebalance` plus positional `config`, and hardcodes `BatchYFinanceQuoteService()`. Note: `divest` parser help text mentions *"and reinvest"*, though `[cli.py:divest_portfolio]` only calls `portfolio.divest()`; `[cli.py:rebalance]` passes the `sell_overweight()` log into `invest_excess_cash(transaction_log)`, so its empty check and final printout reflect combined sells and buys.

## Side Effects

- **In-Memory State Mutations**:
  - `[holding.py:Holding.buy]` and `[holding.py:Holding.sell]`: Mutate `self.shares` in memory (delegated from `[asset_class.py:LeafAssetClass]` and `[asset_class.py:CompositeAssetClass]`).
  - `[portfolio.py:Portfolio.invest_excess_cash]`, `[portfolio.py:Portfolio.sell_overweight]`, and `[portfolio.py:Portfolio.divest]`: Mutate `self.cash_value`, underlying `Holding.shares`, and caller-supplied `Transactions` (if provided).
  - `[transaction.py:Transactions.append]`: Mutates `self._transactions` (and caller's list if passed into `__init__`).
  - `[asset_class.py:AssetClass.visit]`, `[holding.py:Holding.visit]`, `[snapshot.py:PortfolioSnapshotter.visit_asset_class]`, and `[snapshot.py:PortfolioSnapshotter.visit_holding]`: Mutate `PortfolioSnapshotter.snapshot` collections during traversal.
  - `[quote_service.py:YFinanceQuoteService._get_ticker_info]` and `[quote_service.py:BatchYFinanceQuoteService.cache]`: Mutate internal `_info_cache` / `_data` caches.
- **Network & Disk I/O**:
  - `[portfolio_loader.py:PortfolioLoader.load_from_file]`: Reads YAML configuration files from disk via `open(config_file)` and mutates parsed `data["cash_value"]` when `cash_override` is provided.
  - `[quote_service.py:YFinanceQuoteService._get_ticker_info]` and `[quote_service.py:BatchYFinanceQuoteService.cache]`: Perform outbound network calls via `yfinance.Ticker(ticker).info` and `yfinance.download(...)` (triggered through `[portfolio_loader.py:PortfolioLoader._load_from_data]`, `[holding.py:Holding.from_quote_service]`, and `[cli.py:main]`).
- **Warnings & Console Output**:
  - `[price_validation.py:validate_prices]`: Emits Python warnings via `warnings.warn()` on price anomalies.
  - `[cli.py:print_snapshot]`, `[cli.py:print_transactions]`, `[cli.py:invest_excess_cash]`, `[cli.py:divest_portfolio]`, `[cli.py:rebalance]`, and `[cli.py:main]`: Print formatted portfolio summaries and transaction tables to stdout.

## Verification

- Run: `uv run python -m unittest discover tests`
