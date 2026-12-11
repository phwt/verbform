import os

# Anki paths
ANKI_COLLECTION_PATH = os.path.expanduser("~/Library/Application Support/Anki2/User 1/collection.anki2")
ANKI_MEDIA_PATH = os.path.expanduser("~/Library/Application Support/Anki2/User 1/collection.media")

# Anki configuration
DECK_NAME = "Deutsch"
MODEL_NAME = "VerbForm"

# Language settings
LANGUAGE = "en"  # Change this to your desired language (fr, es, en, etc.)
BASE_URL = "https://www.verbformen.de"
ALT_BASE_URL = "https://verben.de"

# VerbForm URLs
GITHUB_URL = "https://github.com/kmoragap/verbform"
WIKI_URL = f"{GITHUB_URL}/wiki"
ISSUES_URL = f"{GITHUB_URL}/issues"

# Deck options
CREATE_REVERSE = False
CREATE_CLOZE = False

# Rate limiting (prevents HTTP 429 errors when mass-scraping)
REQUEST_DELAY = 2  # Seconds between requests (reduced with session caching)
MAX_RETRIES = 3  # Retry attempts for HTTP 429 errors
