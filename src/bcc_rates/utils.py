import re
import ssl
import requests
import urllib3
import aiohttp
from typing import List, Optional, Tuple

from decimal import Decimal, InvalidOperation
from bs4 import BeautifulSoup
from .base import SourceValue
from . import settings

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Currency codes are the three-letter ISO 4217 codes used in the rates table
CURRENCY_CODE_PATTERN = re.compile(r"^[A-Z]{3}$")
CDF_PATTERN = re.compile(r"CDF", re.IGNORECASE)
# Keeps digits, decimal separators and sign only (drops spaces, U+202F, %...)
NON_NUMERIC_PATTERN = re.compile(r"[^\d,.\-]")


def _normalize_header(text: str) -> str:
    """Normalize a table header for comparison."""
    return re.sub(r"\s+", " ", text).strip().lower()


def _parse_rate(text: str) -> Optional[Decimal]:
    """Convert a BCC-formatted rate (e.g. '2\u202f265,5900 CDF') to Decimal."""
    cleaned = NON_NUMERIC_PATTERN.sub("", CDF_PATTERN.sub("", text))
    if not cleaned:
        return None

    if "," in cleaned and "." in cleaned:
        # French formatting: dots group thousands, comma is the decimal mark
        cleaned = cleaned.replace(".", "").replace(",", ".")
    else:
        cleaned = cleaned.replace(",", ".")

    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _find_rate_columns(table) -> Optional[Tuple[int, int]]:
    """Return the (code, selling rate) column indexes of a rates table."""
    headers = [_normalize_header(th.get_text()) for th in table.find_all("th")]

    if "code" not in headers or "vente" not in headers:
        return None

    return headers.index("code"), headers.index("vente")


def parse_data(html_content: str) -> List[SourceValue]:
    """Parse HTML content to extract currency exchange rates.

    Reads the official rates table published on
    https://www.bcc.cd/marche-des-changes/cours-de-change and keeps the
    selling rate ("Vente", in CDF) of each listed currency.

    Args:
        html_content: HTML string containing the rates table

    Returns:
        List of SourceValue objects with currency codes and rates in CDF
    """
    soup = BeautifulSoup(html_content, "html.parser")

    columns = None
    table = None
    for candidate in soup.find_all("table"):
        columns = _find_rate_columns(candidate)
        if columns is not None:
            table = candidate
            break

    if table is None or columns is None:
        return []

    code_idx, rate_idx = columns
    currency_data = []

    # Data rows live in the table body; their CSS classes are not stable
    body = table.find("tbody") or table

    for row in body.find_all("tr"):
        cells = row.find_all("td")
        if len(cells) <= max(code_idx, rate_idx):
            continue

        currency_code = cells[code_idx].get_text(strip=True).upper()
        if not CURRENCY_CODE_PATTERN.match(currency_code):
            continue

        rate = _parse_rate(cells[rate_idx].get_text(strip=True))
        if rate is None:
            continue

        currency_data.append(SourceValue(currency=currency_code, amount=rate))

    return currency_data


def load_data(url: str, timeout: int = 30) -> Optional[str]:
    """Load HTML content from URL synchronously.

    Args:
        url: URL to fetch data from
        timeout: Request timeout in seconds

    Returns:
        HTML content as string, or None if request fails
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=timeout, verify=settings.SSL_VERIFY)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"Error loading data from {url}: {e}")
        return None


async def aload_data(url: str, timeout: int = 30) -> Optional[str]:
    """Load HTML content from URL asynchronously.

    Args:
        url: URL to fetch data from
        timeout: Request timeout in seconds

    Returns:
        HTML content as string, or None if request fails
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

        if not settings.SSL_VERIFY:
            ssl_context: ssl.SSLContext | bool = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
        else:
            ssl_context = True
        timeout_config = aiohttp.ClientTimeout(total=timeout)
        async with aiohttp.ClientSession(
            timeout=timeout_config, trust_env=True
        ) as session:
            async with session.get(url, headers=headers, ssl=ssl_context) as response:
                response.raise_for_status()
                return await response.text()

    except aiohttp.ClientError as e:
        print(f"Error loading data from {url}: {e}")
        return None
