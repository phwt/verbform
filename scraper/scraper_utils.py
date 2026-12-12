import time
import random
import cloudscraper
from bs4 import BeautifulSoup
from urllib.parse import quote, urlencode, urlparse


# Session cache to reuse cloudscraper sessions across requests
# This avoids solving Cloudflare challenges repeatedly
_session_cache = {}


def get_scraper_for_domain(domain):
    """
    Get or create a cloudscraper session for a specific domain.
    Sessions are cached to preserve cookies and avoid re-solving challenges.
    """
    if domain not in _session_cache:
        _session_cache[domain] = cloudscraper.create_scraper(
            browser='chrome',
            delay=10,  # Delay for Cloudflare challenge solving (first request only)
        )
    return _session_cache[domain]


def fetch_with_retry(url, headers, config, max_retries=3, base_delay=2):
    """
    Fetch URL with rate limiting and Cloudflare bypass using cloudscraper.

    Args:
        url: The URL to fetch
        headers: HTTP headers for the request
        config: Configuration object with REQUEST_DELAY attribute
        max_retries: Maximum number of retry attempts (default: 3)
        base_delay: Base delay in seconds (default: 2)

    Returns:
        Tuple of (response, error_message):
        - On success: (response, None)
        - On failure: (None, error_message)
    """
    delay = getattr(config, 'REQUEST_DELAY', base_delay)

    # Extract domain for session caching
    parsed_url = urlparse(url)
    domain = parsed_url.netloc

    # Get or create a cached session for this domain
    scraper = get_scraper_for_domain(domain)

    for attempt in range(max_retries):
        try:
            # Add random jitter to delay for more human-like behavior
            jitter = random.uniform(0.8, 1.2)
            sleep_time = delay * jitter

            if attempt > 0:
                sleep_time = delay * (2 ** attempt) * jitter
                print(f"Rate limited. Waiting {sleep_time:.1f}s before retry...")
            else:
                time.sleep(sleep_time)

            response = scraper.get(url, headers=headers, timeout=10)

            if response.status_code == 200:
                return response, None

            if response.status_code == 429:
                if attempt < max_retries - 1:
                    continue
                else:
                    return None, (
                        f"HTTP 429: Rate limited. Try increasing REQUEST_DELAY in config.py "
                        f"or wait a while before trying again."
                    )

            return None, f"HTTP {response.status_code}: Could not access page"

        except Exception as e:
            if attempt < max_retries - 1:
                continue
            return None, f"Request error: {str(e)}"

    return None, "Max retries exceeded"


def styled_entry_url(word, word_type):
    """Return the public Verbformen page for a scraped entry."""
    word_path = quote(word, safe="")
    paths = {
        "verb": f"/conjugation/{word_path}.htm",
        "noun": f"/declension/nouns/{word_path}.htm",
        "adjective": f"/declension/adjectives/{word_path}.htm",
    }
    if word_type == "adverb":
        return f"https://www.verbformen.com/?{urlencode({'w': word})}"
    if word_type not in paths:
        raise ValueError(f"Unsupported word type for entry link: {word_type}")
    return f"https://www.verbformen.com{paths[word_type]}"


def extract_cefr_level(word, word_type, config):
    """Find a word's CEFR level in Verbformen's dictionary search results."""
    result_ids = {
        "verb": "vStckInfverb:",
        "noun": "vStckInfsubstantiv:",
        "adjective": "vStckInfadjektiv:",
        "adverb": "vStckInfadverb:",
    }
    if word_type not in result_ids:
        raise ValueError(f"Unsupported word type for CEFR lookup: {word_type}")

    url = f"{config.BASE_URL}/suche/?{urlencode({'w': word})}"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }
    response, error = fetch_with_retry(url, headers, config)
    if error:
        print(f"Warning: Could not fetch CEFR level for '{word}': {error}")
        return ""

    expected_prefix = result_ids[word_type]
    soup = BeautifulSoup(response.text, "html.parser")
    for result in soup.select("div.bTrf"):
        entry = next(
            (
                tag
                for tag in result.find_all(id=True)
                if tag["id"].startswith(expected_prefix)
                and tag["id"][len(expected_prefix):].casefold() == word.casefold()
            ),
            None,
        )
        if entry:
            level = result.select_one(".bZrt")
            return level.get_text(strip=True) if level else ""

    return ""
