# src

## Overview

Python source root (`src`-layout configured in `pyproject.toml` via `[tool.setuptools.packages.find]`) containing the installable `asset_allocation` package.

## Subdirectories & Boundaries

- `asset_allocation`: [asset_allocation/README.md](./asset_allocation/README.md) - Core portfolio asset allocation domain model, rebalancing/investment/divestment algorithms, YAML loader, Yahoo Finance quote services, price validation, snapshotting, transaction log, and CLI entry point.
