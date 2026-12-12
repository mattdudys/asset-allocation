from __future__ import annotations

import yaml

from .asset_class import AssetClass, CompositeAssetClass, LeafAssetClass
from .holding import Holding
from .portfolio import Portfolio
from .quote_service import FakeQuoteService, QuoteService


class PortfolioLoader:
    """Loads portfolio configuration from YAML files."""

    def __init__(self, quote_service: QuoteService | None = None):
        self.quote_service = quote_service or FakeQuoteService({})

    def _tickers_within_asset_classes(self, data: dict) -> set[str]:
        """Extract tickers from the asset class hierarchy without constructing the tree."""
        tickers = set()
        # If data contains "asset_classes", it's a composite node.
        asset_classes = data.get("asset_classes", [])
        for asset_class in asset_classes:
            tickers.update(self._tickers_within_asset_classes(asset_class))
        if "holdings" in data:
            # Leaf node with holdings
            tickers.update(data.get("holdings", []))
        return tickers

    def _create_asset_class(self, data: dict, holdings: dict[str, int]) -> AssetClass:
        """Create an AssetClass from the hierarchy data."""
        name = data["name"]

        # If this is a composite node (has subcategories)
        if "asset_classes" in data:
            children = [
                self._create_asset_class(child, holdings)
                for child in data["asset_classes"]
            ]
            return CompositeAssetClass(name, children)

        # Otherwise it's a leaf node with holdings
        target_weight = data["target_weight"]
        holding_objects = []
        for ticker in data["holdings"]:
            shares = holdings.get(ticker, 0.0)
            holding_objects.append(
                Holding.from_quote_service(ticker, shares, self.quote_service)
            )

        return LeafAssetClass(name, target_weight, holding_objects)

    def load_from_file(
        self, config_file: str, cash_override: float | None = None
    ) -> Portfolio:
        """Load a portfolio from a single YAML configuration file.

        Args:
            config_file: Path to the YAML configuration file.
            cash_override: If provided, replaces the cash_value in the file.
        """
        with open(config_file) as f:
            data = yaml.safe_load(f)
        if cash_override is not None:
            data["cash_value"] = cash_override
        return self._load_from_data(data)

    def load_from_string(self, yaml_string: str) -> Portfolio:
        """Load a portfolio from a YAML string."""
        data = yaml.safe_load(yaml_string)
        return self._load_from_data(data)

    def _load_from_data(self, data: dict) -> Portfolio:
        """Load a portfolio from a dictionary."""
        # Extract cash values
        cash_value = data.get("cash_value", 0.0)
        cash_target = data.get("cash_target", 0.0)

        # Download prices for all tickers referenced in one batch.
        tickers = self._tickers_within_asset_classes(data) | set(
            data.get("holdings", {}).keys()
        )
        self.quote_service.cache(list(tickers))

        # Create the asset class hierarchy
        children = [
            self._create_asset_class(asset_class, data["holdings"])
            for asset_class in data["asset_classes"]
        ]

        return Portfolio(
            cash_value=cash_value, cash_target=cash_target, children=children
        )
