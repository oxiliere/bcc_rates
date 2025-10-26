import unittest
import asyncio
from unittest.mock import patch, Mock, AsyncMock
from decimal import Decimal
from dinero import Dinero, currencies

from bcc_rates.base import SourceValue, CurrencyMixin
from bcc_rates.utils import parse_data, load_data, aload_data
from bcc_rates.bcc import BCCBankSource, AsyncBCCBankSource
from bcc_rates.exceptions import InvalidCurrency


# Mock HTML data for testing
MOCK_HTML = """
<div class="changes_tableau">
    <div class="changes_row row">
        <div class="devise col-lg-2 col-md-3 col-sm-3 col-xs-2">USD</div>
        <div class="valeur col-lg-8 col-md-7 col-sm-7 col-xs-8">2 221,9798 <span>CDF</span></div>
        <div class="up_down col-lg-2 col-md-2 col-sm-2 col-xs-2"><i class="fa fa-arrow-down currency_red"></i></div>
    </div>
    <div class="changes_row row">
        <div class="devise col-lg-2 col-md-3 col-sm-3 col-xs-2">EUR</div>
        <div class="valeur col-lg-8 col-md-7 col-sm-7 col-xs-8">2 579,2370 <span>CDF</span></div>
        <div class="up_down col-lg-2 col-md-2 col-sm-2 col-xs-2"><i class="fa fa-arrow-up currency_green"></i></div>
    </div>
    <div class="changes_row row">
        <div class="devise col-lg-2 col-md-3 col-sm-3 col-xs-2">GBP</div>
        <div class="valeur col-lg-8 col-md-7 col-sm-7 col-xs-8">2 961,8501 <span>CDF</span></div>
        <div class="up_down col-lg-2 col-md-2 col-sm-2 col-xs-2"><i class="fa fa-arrow-up currency_green"></i></div>
    </div>
</div>
"""


class TestSourceValue(unittest.TestCase):
    """Test SourceValue dataclass."""

    def test_source_value_creation(self):
        """Test creating SourceValue instances."""
        sv = SourceValue("USD", Decimal("2221.9798"))
        self.assertEqual(sv.currency, "USD")
        self.assertEqual(sv.amount, Decimal("2221.9798"))

    def test_source_value_with_different_types(self):
        """Test SourceValue with different amount types."""
        sv_int = SourceValue("EUR", 2579)
        sv_float = SourceValue("GBP", 2961.8501)
        sv_str = SourceValue("JPY", "14.5257")

        self.assertEqual(sv_int.amount, 2579)
        self.assertEqual(sv_float.amount, 2961.8501)
        self.assertEqual(sv_str.amount, "14.5257")


class TestCurrencyMixin(unittest.TestCase):
    """Test CurrencyMixin functionality."""

    def setUp(self):
        """Set up test fixture."""

        class TestClass(CurrencyMixin):
            pass

        self.mixin = TestClass()

    def test_get_currency_valid(self):
        """Test getting valid currencies."""
        usd = self.mixin.get_currency("USD")
        eur = self.mixin.get_currency("eur")  # Test case insensitive

        self.assertEqual(usd.get("code"), "USD")
        self.assertEqual(eur.get("code"), "EUR")

    def test_get_currency_invalid(self):
        """Test getting invalid currency raises exception."""
        with self.assertRaises(InvalidCurrency):
            self.mixin.get_currency("INVALID")


class TestUtils(unittest.TestCase):
    """Test utility functions."""

    def test_parse_data(self):
        """Test parsing HTML data."""
        result = parse_data(MOCK_HTML)

        self.assertEqual(len(result), 3)

        # Check USD
        usd = next(r for r in result if r.currency == "USD")
        self.assertEqual(usd.currency, "USD")
        self.assertEqual(usd.amount, Decimal("2221.9798"))

        # Check EUR
        eur = next(r for r in result if r.currency == "EUR")
        self.assertEqual(eur.currency, "EUR")
        self.assertEqual(eur.amount, Decimal("2579.2370"))

        # Check GBP
        gbp = next(r for r in result if r.currency == "GBP")
        self.assertEqual(gbp.currency, "GBP")
        self.assertEqual(gbp.amount, Decimal("2961.8501"))

    def test_parse_data_empty(self):
        """Test parsing empty HTML."""
        result = parse_data("<html></html>")
        self.assertEqual(len(result), 0)

    @patch("bcc_rates.utils.requests.get")
    def test_load_data_success(self, mock_get):
        """Test successful data loading."""
        mock_response = Mock()
        mock_response.text = MOCK_HTML
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        result = load_data("http://test.com")

        self.assertEqual(result, MOCK_HTML)
        mock_get.assert_called_once()

    @patch("bcc_rates.utils.requests.get")
    def test_load_data_failure(self, mock_get):
        """Test failed data loading."""
        import requests

        mock_get.side_effect = requests.RequestException("Network error")

        result = load_data("http://test.com")

        self.assertIsNone(result)

    @patch("bcc_rates.utils.aiohttp.ClientSession.get")
    async def test_aload_data_success(self, mock_get):
        """Test successful async data loading."""
        mock_response = AsyncMock()
        mock_response.text.return_value = MOCK_HTML
        mock_response.raise_for_status.return_value = None
        mock_get.return_value.__aenter__.return_value = mock_response

        result = await aload_data("http://test.com")

        self.assertEqual(result, MOCK_HTML)

    @patch("bcc_rates.utils.aiohttp.ClientSession.get")
    async def test_aload_data_failure(self, mock_get):
        """Test failed async data loading."""
        mock_get.side_effect = Exception("Network error")

        result = await aload_data("http://test.com")

        self.assertIsNone(result)


class TestBCCBankSource(unittest.TestCase):
    """Test synchronous BCC bank source."""

    def setUp(self):
        """Set up test fixture."""
        self.bcc = BCCBankSource("http://test.com")

    @patch("bcc_rates.bcc.load_data")
    def test_sync(self, mock_load):
        """Test sync method."""
        mock_load.return_value = MOCK_HTML

        result = self.bcc.sync()

        self.assertEqual(len(result), 3)
        mock_load.assert_called_once_with("http://test.com")

    @patch("bcc_rates.bcc.load_data")
    def test_sync_with_cache(self, mock_load):
        """Test sync with caching."""
        mock_load.return_value = MOCK_HTML

        result = self.bcc.sync(cache=True)

        self.assertEqual(len(result), 3)
        self.assertTrue(self.bcc._cache_valid)
        self.assertEqual(len(self.bcc._cache), 3)

    @patch("bcc_rates.bcc.load_data")
    def test_get_value(self, mock_load):
        """Test getting single currency value."""
        mock_load.return_value = MOCK_HTML

        usd_value = self.bcc.get_value("USD")

        self.assertEqual(usd_value.currency, "USD")
        self.assertEqual(usd_value.amount, Decimal("2221.9798"))

    @patch("bcc_rates.bcc.load_data")
    def test_get_value_case_insensitive(self, mock_load):
        """Test getting currency value is case insensitive."""
        mock_load.return_value = MOCK_HTML

        usd_value = self.bcc.get_value("usd")

        self.assertEqual(usd_value.currency, "USD")

    @patch("bcc_rates.bcc.load_data")
    def test_get_value_not_found(self, mock_load):
        """Test getting non-existent currency."""
        mock_load.return_value = MOCK_HTML

        with self.assertRaises(ValueError):
            self.bcc.get_value("XYZ")

    @patch("bcc_rates.bcc.load_data")
    def test_get_values_all(self, mock_load):
        """Test getting all currency values."""
        mock_load.return_value = MOCK_HTML

        values = self.bcc.get_values()

        self.assertEqual(len(values), 3)

    @patch("bcc_rates.bcc.load_data")
    def test_get_values_specific(self, mock_load):
        """Test getting specific currency values."""
        mock_load.return_value = MOCK_HTML

        values = self.bcc.get_values(["USD", "EUR"])

        self.assertEqual(len(values), 2)
        currencies_found = [v.currency for v in values]
        self.assertIn("USD", currencies_found)
        self.assertIn("EUR", currencies_found)

    @patch("bcc_rates.bcc.load_data")
    def test_sync_connection_error(self, mock_load):
        """Test sync with connection error."""
        mock_load.return_value = None

        with self.assertRaises(ConnectionError):
            self.bcc.sync()

    @patch("bcc_rates.bcc.load_data")
    def test_currency_conversion(self, mock_load):
        """Test currency conversion functionality."""
        mock_load.return_value = MOCK_HTML

        # Create test Dinero amount
        usd_amount = Dinero(100, currencies.USD)

        # Convert to EUR
        eur_amount = self.bcc.to(usd_amount, "EUR")

        self.assertEqual(eur_amount.code, "EUR")
        self.assertGreater(eur_amount.amount, 0)


class TestAsyncBCCBankSource(unittest.TestCase):
    """Test asynchronous BCC bank source."""

    def setUp(self):
        """Set up test fixture."""
        self.bcc = AsyncBCCBankSource("http://test.com")

    @patch("bcc_rates.bcc.aload_data")
    async def test_sync(self, mock_aload):
        """Test async sync method."""
        mock_aload.return_value = MOCK_HTML

        result = await self.bcc.sync()

        self.assertEqual(len(result), 3)
        mock_aload.assert_called_once_with("http://test.com")

    @patch("bcc_rates.bcc.aload_data")
    async def test_sync_with_cache(self, mock_aload):
        """Test async sync with caching."""
        mock_aload.return_value = MOCK_HTML

        result = await self.bcc.sync(cache=True)

        self.assertEqual(len(result), 3)
        self.assertTrue(self.bcc._cache_valid)
        self.assertEqual(len(self.bcc._cache), 3)

    @patch("bcc_rates.bcc.aload_data")
    async def test_get_value(self, mock_aload):
        """Test getting single currency value async."""
        mock_aload.return_value = MOCK_HTML

        usd_value = await self.bcc.get_value("USD")

        self.assertEqual(usd_value.currency, "USD")
        self.assertEqual(usd_value.amount, Decimal("2221.9798"))

    @patch("bcc_rates.bcc.aload_data")
    async def test_get_value_not_found(self, mock_aload):
        """Test getting non-existent currency async."""
        mock_aload.return_value = MOCK_HTML

        with self.assertRaises(ValueError):
            await self.bcc.get_value("XYZ")

    @patch("bcc_rates.bcc.aload_data")
    async def test_get_values_all(self, mock_aload):
        """Test getting all currency values async."""
        mock_aload.return_value = MOCK_HTML

        values = await self.bcc.get_values()

        self.assertEqual(len(values), 3)

    @patch("bcc_rates.bcc.aload_data")
    async def test_get_values_specific(self, mock_aload):
        """Test getting specific currency values async."""
        mock_aload.return_value = MOCK_HTML

        values = await self.bcc.get_values(["USD", "EUR"])

        self.assertEqual(len(values), 2)

    @patch("bcc_rates.bcc.aload_data")
    async def test_sync_connection_error(self, mock_aload):
        """Test async sync with connection error."""
        mock_aload.return_value = None

        with self.assertRaises(ConnectionError):
            await self.bcc.sync()

    @patch("bcc_rates.bcc.aload_data")
    async def test_currency_conversion(self, mock_aload):
        """Test async currency conversion functionality."""
        mock_aload.return_value = MOCK_HTML

        # Create test Dinero amount
        usd_amount = Dinero(100, currencies.USD)

        # Convert to EUR
        eur_amount = await self.bcc.to(usd_amount, "EUR")

        self.assertEqual(eur_amount.code, "EUR")
        self.assertGreater(eur_amount.amount, 0)


class AsyncTestRunner:
    """Helper class to run async tests."""

    @staticmethod
    def run_async_test(test_method):
        """Run an async test method."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(test_method())
        finally:
            loop.close()


if __name__ == "__main__":
    # Run sync tests
    unittest.main(verbosity=2, exit=False)

    # Run async tests manually
    print("\n" + "=" * 50)
    print("Running Async Tests")
    print("=" * 50)

    async_test_suite = TestAsyncBCCBankSource()
    async_test_suite.setUp()

    async_tests = [
        async_test_suite.test_sync,
        async_test_suite.test_sync_with_cache,
        async_test_suite.test_get_value,
        async_test_suite.test_get_value_not_found,
        async_test_suite.test_get_values_all,
        async_test_suite.test_get_values_specific,
        async_test_suite.test_sync_connection_error,
        async_test_suite.test_currency_conversion,
    ]

    for test in async_tests:
        try:
            AsyncTestRunner.run_async_test(test)
            print(f"✓ {test.__name__}")
        except Exception as e:
            print(f"✗ {test.__name__}: {e}")
