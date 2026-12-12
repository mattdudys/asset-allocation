import io
import unittest
from contextlib import redirect_stdout

from asset_allocation.asset_class import LeafAssetClass
from asset_allocation.cli import rebalance
from asset_allocation.holding import Holding
from asset_allocation.portfolio import Portfolio


class TestCLIRebalance(unittest.TestCase):
    """Tests for CLI rebalance per-phase output."""

    def test_rebalance_sells_without_buys_reports_no_buys(self):
        """Test that rebalance reports no buys when sells do not yield enough excess cash."""
        # VTI starts overweight (60% vs 50% target); selling 2 shares at $100 brings
        # VTI back to 50% ($400/$800) and cash to $200, matching cash_target ($200)
        # so $0 excess cash remains for buys.
        vti = Holding("VTI", shares=6, price=100.0)
        bnd = Holding("BND", shares=4, price=100.0)
        portfolio = Portfolio(
            cash_value=0.0,
            cash_target=200.0,
            children=[
                LeafAssetClass("Equity", 0.5, [vti]),
                LeafAssetClass("Bonds", 0.5, [bnd]),
            ],
        )

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            rebalance(portfolio)
        output = buffer.getvalue()

        sell_section, invest_section = output.split("Investing excess cash...")
        self.assertIn("BuySell.SELL", sell_section)
        self.assertIn("VTI", sell_section)
        self.assertIn(
            "Not enough excess cash to buy anything. No transactions were made.",
            invest_section,
        )
        self.assertNotIn("Invested $", invest_section)
        self.assertNotIn("BuySell.SELL", invest_section)

    def test_rebalance_prints_per_phase_transactions_separately(self):
        """Test that sell and invest sections each print only their own transactions."""
        # VTI is overweight (70% vs 50% target) and cash_target is 0, so selling VTI
        # produces excess cash used to buy BND.
        vti = Holding("VTI", shares=7, price=100.0)
        bnd = Holding("BND", shares=3, price=100.0)
        portfolio = Portfolio(
            cash_value=0.0,
            cash_target=0.0,
            children=[
                LeafAssetClass("Equity", 0.5, [vti]),
                LeafAssetClass("Bonds", 0.5, [bnd]),
            ],
        )

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            rebalance(portfolio)
        output = buffer.getvalue()

        sell_section, invest_section = output.split("Investing excess cash...")
        self.assertIn("BuySell.SELL", sell_section)
        self.assertNotIn("BuySell.BUY", sell_section)
        self.assertIn("BuySell.BUY", invest_section)
        self.assertNotIn("BuySell.SELL", invest_section)
