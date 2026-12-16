import time
import random
import unicodedata
import cloudscraper
from bs4 import BeautifulSoup
from urllib.parse import quote, unquote, urlencode, urlparse


# Session cache to reuse cloudscraper sessions across requests
# This avoids solving Cloudflare challenges repeatedly
_session_cache = {}
_word_entry_cache = {}
_word_candidate_cache = {}

_WORD_RESULT_PREFIXES = {
    "verb": "vStckInfverb:",
    "noun": "vStckInfsubstantiv:",
    "adjective": "vStckInfadjektiv:",
    "adverb": "vStckInfadverb:",
}
_VERB_DETAIL_PATH_MARKERS = ("/konjugation/", "/conjugation/")


def _normalized_word(word):
    return unicodedata.normalize("NFC", word).casefold().replace("·", "")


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
    word_path = quote(word, safe="=")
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


def _entry_matches_word(entry, word, word_type):
    headword_container = entry.find(
        "div",
        style=lambda value: value and "display: flex" in value,
    )
    headword = headword_container.find("q") if headword_container else None
    if (
        headword
        and _normalized_word(headword.get_text("", strip=True))
        == _normalized_word(word)
    ):
        return True

    if word_type != "noun":
        return False

    forms = entry.find(
        "p",
        class_="r1Zeile",
        style=lambda value: value and "font-size" in value,
    )
    return bool(
        forms
        and any(
            _normalized_word(form.get_text("", strip=True))
            == _normalized_word(word)
            for form in forms.find_all("q")
        )
    )


def _candidate_word(entry, entry_id, word_type):
    prefix = _WORD_RESULT_PREFIXES[word_type]
    variant_id = entry_id.partition("#")[2]
    fallback_word = None

    for detail_link in entry.find_all("a", href=True):
        path = urlparse(detail_link["href"]).path
        if word_type == "verb" and not any(
            marker in path.lower() for marker in _VERB_DETAIL_PATH_MARKERS
        ):
            continue

        slug = path.rsplit("/", 1)[-1]
        if not slug.endswith(".htm"):
            continue

        candidate_word = unquote(slug[:-4])
        if fallback_word is None:
            fallback_word = candidate_word
        if word_type != "verb":
            return candidate_word
        if variant_id and (
            _normalized_word(candidate_word).replace("-", "").replace("=", "")
            == _normalized_word(variant_id).replace("-", "").replace("=", "")
        ):
            return candidate_word

    if fallback_word is not None:
        return fallback_word
    return entry_id[len(prefix):].split("#", 1)[0]


def lookup_word_candidates(word, config):
    """Return matching entries, including noun declension forms."""
    search_word = unicodedata.normalize("NFC", word)
    url = f"{config.BASE_URL}/suche/?{urlencode({'w': search_word})}"
    cache_key = (config.BASE_URL.rstrip("/"), _normalized_word(search_word))
    if cache_key in _word_candidate_cache:
        return [dict(candidate) for candidate in _word_candidate_cache[cache_key]]

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }
    response, error = fetch_with_retry(url, headers, config)
    if error:
        print(f"Error: Could not look up '{word}': {error}")
        return None

    soup = BeautifulSoup(response.text, "html.parser")
    candidates = []
    seen = set()
    for result in soup.select("div.bTrf"):
        level = result.select_one(".bZrt")
        level = level.get_text(strip=True) if level else ""
        for entry in result.find_all(id=True):
            entry_id = entry["id"]
            for word_type, prefix in _WORD_RESULT_PREFIXES.items():
                if not entry_id.startswith(prefix) or not _entry_matches_word(
                    entry, word, word_type
                ):
                    continue
                candidate_word = _candidate_word(entry, entry_id, word_type)
                candidate_key = (word_type, _normalized_word(candidate_word))
                if candidate_key in seen:
                    continue
                seen.add(candidate_key)
                candidates.append({
                    "type": word_type,
                    "word": candidate_word,
                    "cefr_level": level,
                })

                canonical_key = (
                    config.BASE_URL.rstrip("/"),
                    _normalized_word(candidate_word),
                )
                _word_entry_cache.setdefault(canonical_key, {}).setdefault(
                    word_type, level
                )

    _word_candidate_cache[cache_key] = candidates
    entries = {}
    for candidate in candidates:
        entries.setdefault(candidate["type"], candidate["cefr_level"])
    _word_entry_cache[cache_key] = entries
    return [dict(candidate) for candidate in candidates]


def lookup_word_entries(word, config):
    """Return matching parts of speech and CEFR levels for a word."""
    cache_key = (config.BASE_URL.rstrip("/"), _normalized_word(word))
    if cache_key in _word_entry_cache:
        return dict(_word_entry_cache[cache_key])

    candidates = lookup_word_candidates(word, config)
    if candidates is None:
        return None

    entries = {}
    for candidate in candidates:
        entries.setdefault(candidate["type"], candidate["cefr_level"])
    return entries


def extract_cefr_level(word, word_type, config):
    """Find a word's CEFR level in Verbformen's dictionary search results."""
    if word_type not in _WORD_RESULT_PREFIXES:
        raise ValueError(f"Unsupported word type for CEFR lookup: {word_type}")

    entries = lookup_word_entries(word, config)
    return entries.get(word_type, "") if entries is not None else ""
