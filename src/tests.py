import unittest
from unittest.mock import patch, Mock, AsyncMock
from decimal import Decimal

import aiohttp
from dinero import Dinero, currencies

from bcc_rates.base import SourceValue, CurrencyMixin
from bcc_rates.utils import parse_data, load_data, aload_data
from bcc_rates.bcc import BCCBankSource, AsyncBCCBankSource
from bcc_rates.exceptions import InvalidCurrency


# Mock HTML data for testing (structure of
# https://www.bcc.cd/marche-des-changes/cours-de-change)
MOCK_HTML = """
<table class="min-w-full divide-y divide-slate-200">
    <thead class="bg-slate-50">
        <tr>
            <th class="px-4 py-3 text-left">Code</th>
            <th class="px-4 py-3 text-left">Devise</th>
            <th class="px-4 py-3 text-right">Moyen</th>
            <th class="px-4 py-3 text-right">Achat</th>
            <th class="px-4 py-3 text-right">Vente</th>
            <th class="px-4 py-3 text-right">1j</th>
            <th class="px-4 py-3 text-right">7 jours</th>
            <th class="px-4 py-3 text-center">Tendance 60j</th>
        </tr>
    </thead>
    <tbody class="divide-y divide-slate-100 bg-white">
        <tr class="cursor-pointer transition hover:bg-slate-50" aria-selected="false">
            <td class="px-4 py-3 text-sm font-semibold text-[#005CA9]">USD</td>
            <td class="px-4 py-3 text-sm text-slate-700"><span class="inline-flex items-center gap-2"><span class="fi fi-us"></span> <!-- -->Dollar américain</span></td>
            <td class="px-4 py-3 text-right font-mono text-sm">2\u202f221,9798</td>
            <td class="px-4 py-3 text-right font-mono text-sm">2\u202f171,5000</td>
            <td class="px-4 py-3 text-right font-mono text-sm">2\u202f272,4596</td>
            <td class="px-4 py-3 text-right text-sm whitespace-nowrap text-rose-600">0,20 %</td>
            <td class="px-4 py-3 text-right text-sm whitespace-nowrap text-rose-600">0,10 %</td>
            <td class="px-4 py-3 text-center"><svg viewBox="0 0 92 26"></svg></td>
        </tr>
        <tr class="cursor-pointer transition bg-[#EAF6FF]" aria-selected="true">
            <td class="px-4 py-3 text-sm font-semibold text-[#005CA9]">EUR</td>
            <td class="px-4 py-3 text-sm text-slate-700"><span class="inline-flex items-center gap-2"><span class="fi fi-eu"></span> <!-- -->Euro</span></td>
            <td class="px-4 py-3 text-right font-mono text-sm">2\u202f579,2370</td>
            <td class="px-4 py-3 text-right font-mono text-sm">2\u202f521,2469</td>
            <td class="px-4 py-3 text-right font-mono text-sm">2\u202f637,2271</td>
            <td class="px-4 py-3 text-right text-sm whitespace-nowrap text-emerald-600">0,17 %</td>
            <td class="px-4 py-3 text-right text-sm whitespace-nowrap text-emerald-600">1,48 %</td>
            <td class="px-4 py-3 text-center"><svg viewBox="0 0 92 26"></svg></td>
        </tr>
        <tr class="cursor-pointer transition hover:bg-slate-50" aria-selected="false">
            <td class="px-4 py-3 text-sm font-semibold text-[#005CA9]">GBP</td>
            <td class="px-4 py-3 text-sm text-slate-700"><span class="inline-flex items-center gap-2"><span class="fi fi-gb"></span> <!-- -->Livre sterling</span></td>
            <td class="px-4 py-3 text-right font-mono text-sm">2\u202f961,8501</td>
            <td class="px-4 py-3 text-right font-mono text-sm">2\u202f895,2494</td>
            <td class="px-4 py-3 text-right font-mono text-sm">3\u202f028,4508</td>
            <td class="px-4 py-3 text-right text-sm whitespace-nowrap text-rose-600">0,18 %</td>
            <td class="px-4 py-3 text-right text-sm whitespace-nowrap text-rose-600">0,09 %</td>
            <td class="px-4 py-3 text-center"><svg viewBox="0 0 92 26"></svg></td>
        </tr>
    </tbody>
</table>
"""

# Currencies absent from dinero's built-in catalog (XAF, XDR)
MOCK_HTML_EXTRA_CURRENCIES = """
<table>
    <thead><tr><th>Code</th><th>Devise</th><th>Moyen</th></tr></thead>
    <tbody>
        <tr><td>USD</td><td>Dollar américain</td><td>2 265,5900</td></tr>
        <tr><td>XAF</td><td>Franc CFA (CEMAC)</td><td>3,8200</td></tr>
        <tr><td>XDR</td><td>Droits de tirage spéciaux (FMI)</td><td>3 057,5850</td></tr>
    </tbody>
</table>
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

    def test_get_currency_not_in_dinero_catalog(self):
        """Test currencies missing from dinero are still supported."""
        xaf = self.mixin.get_currency("xaf")
        xdr = self.mixin.get_currency("XDR")

        self.assertEqual(xaf["code"], "XAF")
        self.assertEqual(xaf["exponent"], 0)
        self.assertEqual(xdr["code"], "XDR")
        self.assertEqual(xdr["exponent"], 0)


class TestUtils(unittest.IsolatedAsyncioTestCase):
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

    def test_parse_data_ignores_non_rate_tables(self):
        """Test that tables without the expected headers are ignored."""
        html = """
        <table>
            <thead><tr><th>Produit</th><th>Prix</th></tr></thead>
            <tbody><tr><td>USD</td><td>2 265,5900</td></tr></tbody>
        </table>
        """

        self.assertEqual(parse_data(html), [])

    def test_parse_data_skips_rows_without_rate(self):
        """Test that rows with an unparsable rate are skipped."""
        html = """
        <table>
            <thead><tr><th>Code</th><th>Devise</th><th>Moyen</th></tr></thead>
            <tbody>
                <tr><td>USD</td><td>Dollar américain</td><td>2 265,5900</td></tr>
                <tr><td>EUR</td><td>Euro</td><td>-</td></tr>
            </tbody>
        </table>
        """

        result = parse_data(html)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].currency, "USD")
        self.assertEqual(result[0].amount, Decimal("2265.5900"))

    def test_parse_data_with_cdf_suffix(self):
        """Test that a CDF suffix on the rate is ignored."""
        html = """
        <table>
            <thead><tr><th>Code</th><th>Devise</th><th>Moyen</th></tr></thead>
            <tbody>
                <tr><td>USD</td><td>Dollar américain</td><td>2 265,5900 CDF</td></tr>
            </tbody>
        </table>
        """

        result = parse_data(html)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].amount, Decimal("2265.5900"))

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
        mock_response = Mock()
        mock_response.text = AsyncMock(return_value=MOCK_HTML)
        mock_response.raise_for_status.return_value = None
        mock_get.return_value.__aenter__ = AsyncMock(return_value=mock_response)
        mock_get.return_value.__aexit__ = AsyncMock(return_value=False)

        result = await aload_data("http://test.com")

        self.assertEqual(result, MOCK_HTML)

    @patch("bcc_rates.utils.aiohttp.ClientSession.get")
    async def test_aload_data_failure(self, mock_get):
        """Test failed async data loading."""
        mock_get.side_effect = aiohttp.ClientError("Network error")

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
        self.assertGreater(float(eur_amount.amount), 0)

    @patch("bcc_rates.bcc.load_data")
    def test_currency_conversion_with_extra_currency(self, mock_load):
        """Test conversion to a currency missing from dinero's catalog."""
        mock_load.return_value = MOCK_HTML_EXTRA_CURRENCIES

        usd_amount = Dinero(100, currencies.USD)

        xaf_amount = self.bcc.to(usd_amount, "XAF")
        xdr_amount = self.bcc.to(usd_amount, "XDR")

        self.assertEqual(xaf_amount.code, "XAF")
        self.assertGreater(float(xaf_amount.amount), 0)
        self.assertEqual(xdr_amount.code, "XDR")
        self.assertGreater(float(xdr_amount.amount), 0)

    @patch("bcc_rates.bcc.load_data")
    def test_currency_conversion_with_float_amount(self, mock_load):
        """Test conversion with a float amount, as used by the CLI."""
        mock_load.return_value = MOCK_HTML

        result = self.bcc.to(Dinero(100.0, currencies.USD), "EUR")

        self.assertEqual(result.code, "EUR")
        self.assertGreater(float(result.amount), 0)


class TestAsyncBCCBankSource(unittest.IsolatedAsyncioTestCase):
    """Test asynchronous BCC bank source."""

    def setUp(self):
        """Set up test fixture."""
        self.bcc = AsyncBCCBankSource("http://test.com")

    @patch("bcc_rates.bcc.aload_data", new_callable=AsyncMock)
    async def test_sync(self, mock_aload):
        """Test async sync method."""
        mock_aload.return_value = MOCK_HTML

        result = await self.bcc.sync()

        self.assertEqual(len(result), 3)
        mock_aload.assert_called_once_with("http://test.com")

    @patch("bcc_rates.bcc.aload_data", new_callable=AsyncMock)
    async def test_sync_with_cache(self, mock_aload):
        """Test async sync with caching."""
        mock_aload.return_value = MOCK_HTML

        result = await self.bcc.sync(cache=True)

        self.assertEqual(len(result), 3)
        self.assertTrue(self.bcc._cache_valid)
        self.assertEqual(len(self.bcc._cache), 3)

    @patch("bcc_rates.bcc.aload_data", new_callable=AsyncMock)
    async def test_get_value(self, mock_aload):
        """Test getting single currency value async."""
        mock_aload.return_value = MOCK_HTML

        usd_value = await self.bcc.get_value("USD")

        self.assertEqual(usd_value.currency, "USD")
        self.assertEqual(usd_value.amount, Decimal("2221.9798"))

    @patch("bcc_rates.bcc.aload_data", new_callable=AsyncMock)
    async def test_get_value_not_found(self, mock_aload):
        """Test getting non-existent currency async."""
        mock_aload.return_value = MOCK_HTML

        with self.assertRaises(ValueError):
            await self.bcc.get_value("XYZ")

    @patch("bcc_rates.bcc.aload_data", new_callable=AsyncMock)
    async def test_get_values_all(self, mock_aload):
        """Test getting all currency values async."""
        mock_aload.return_value = MOCK_HTML

        values = await self.bcc.get_values()

        self.assertEqual(len(values), 3)

    @patch("bcc_rates.bcc.aload_data", new_callable=AsyncMock)
    async def test_get_values_specific(self, mock_aload):
        """Test getting specific currency values async."""
        mock_aload.return_value = MOCK_HTML

        values = await self.bcc.get_values(["USD", "EUR"])

        self.assertEqual(len(values), 2)

    @patch("bcc_rates.bcc.aload_data", new_callable=AsyncMock)
    async def test_sync_connection_error(self, mock_aload):
        """Test async sync with connection error."""
        mock_aload.return_value = None

        with self.assertRaises(ConnectionError):
            await self.bcc.sync()

    @patch("bcc_rates.bcc.aload_data", new_callable=AsyncMock)
    async def test_currency_conversion(self, mock_aload):
        """Test async currency conversion functionality."""
        mock_aload.return_value = MOCK_HTML

        # Create test Dinero amount
        usd_amount = Dinero(100, currencies.USD)

        # Convert to EUR
        eur_amount = await self.bcc.to(usd_amount, "EUR")

        self.assertEqual(eur_amount.code, "EUR")
        self.assertGreater(float(eur_amount.amount), 0)

    @patch("bcc_rates.bcc.aload_data", new_callable=AsyncMock)
    async def test_currency_conversion_with_float_amount(self, mock_aload):
        """Test async conversion with a float amount, as used by the CLI."""
        mock_aload.return_value = MOCK_HTML

        result = await self.bcc.to(Dinero(100.0, currencies.USD), "EUR")

        self.assertEqual(result.code, "EUR")
        self.assertGreater(float(result.amount), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
