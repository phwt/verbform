import sys
import enum
from pathlib import Path
from colorama import init, Fore, Style

init()

base_path = Path(__file__).resolve().parent
sys.path.extend([str(base_path / 'config'), str(base_path / 'scraper'), str(base_path / 'anki')])

import config
from scraper.verb_scraper import extract_multiple_verbs, normalize_verb_input
from scraper.noun_scraper import extract_multiple_nouns
from scraper.adverb_scraper import extract_multiple_adverbs
from scraper.adjective_scraper import extract_multiple_adjectives
from scraper.scraper_utils import lookup_word_candidates
from anki.anki_utils import add_card_to_anki

Types = enum.Enum('Types', [('VERB', 1), ('NOUN', 2), ('ADVERB', 3), ('ADJECTIVE', 4)])

def main():
    print(f"\n{Fore.CYAN}================================")
    print(f"📚 Welcome to VerbForm! 🇩🇪")
    print(f"================================{Style.RESET_ALL}\n")

    no_wait = '--no-wait' in sys.argv
    if no_wait:
        sys.argv.remove('--no-wait')

    print(f"{Fore.YELLOW}Please make sure that Anki is closed before proceeding.{Style.RESET_ALL}")
    if not no_wait:
        input(f"{Fore.YELLOW}Press Enter to continue once Anki is closed...{Style.RESET_ALL}")
    
    if len(sys.argv) < 2:
        print(f"{Fore.RED}Error: Arguments required{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Usage for automatic lookup: python main.py <word1> <word2> ... <wordN>{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Usage for verbs: python main.py --verb <verb1> <verb2> ... <verbN>{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Usage for nouns: python main.py --noun <noun1> <noun2> ... <nounN>{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Usage for adverbs: python main.py --adverb <adverb1> <adverb2> ... <adverbN>{Style.RESET_ALL}")
        print(f"\n{Fore.CYAN}💡 Pro tip: You can add multiple words at once!{Style.RESET_ALL}")
        return

    if '--cloze' in sys.argv:
        config.CREATE_CLOZE = True
        sys.argv.remove('--cloze')

    if len(sys.argv) < 2:
        print(f"{Fore.RED}Error: At least one word is required{Style.RESET_ALL}")
        return

    if sys.argv[1] == '--verb':
        if len(sys.argv) < 3:
            print(f"{Fore.RED}Error: At least one verb is required after --verb{Style.RESET_ALL}")
            return
        type = Types.VERB
        words = sys.argv[2:]
    elif sys.argv[1] == '--noun':
        if len(sys.argv) < 3:
            print(f"{Fore.RED}Error: At least one noun is required after --noun{Style.RESET_ALL}")
            return
        type = Types.NOUN
        words = sys.argv[2:]
    elif sys.argv[1] == '--adverb':
        if len(sys.argv) < 3:
            print(f"{Fore.RED}Error: At least one adverb is required after --adverb{Style.RESET_ALL}")
            return
        type = Types.ADVERB
        words = sys.argv[2:]
    elif sys.argv[1] == '--adjective':
        if len(sys.argv) < 3:
            print(f"{Fore.RED}Error: At least one adjective is required after --adjective{Style.RESET_ALL}")
            return
        type = Types.ADJECTIVE
        words = sys.argv[2:]
    else:
        words = sys.argv[1:]
        type = None

    scrapers = {
        Types.VERB: (extract_multiple_verbs, "verb", "verbs"),
        Types.NOUN: (extract_multiple_nouns, "noun", "nouns"),
        Types.ADVERB: (extract_multiple_adverbs, "adverb", "adverbs"),
        Types.ADJECTIVE: (extract_multiple_adjectives, "adjective", "adjectives"),
    }

    if type is not None:
        extract_multiple, singular, plural = scrapers[type]
        print(f"{Fore.CYAN}🔍 Searching for information for the {plural}: {Fore.WHITE}{', '.join(words)}...{Style.RESET_ALL}")
        data = extract_multiple(words, config)
        for word, word_data in data.items():
            if word_data:
                print(f"{Fore.GREEN}✅ Adding card for the {singular}: {word}{Style.RESET_ALL}")
                add_card_to_anki(word_data, config)
            else:
                print(f"{Fore.RED}❌ No information found for the {singular}: {word}{Style.RESET_ALL}")
    else:
        print(f"{Fore.CYAN}🔍 Looking up entries for: {Fore.WHITE}{', '.join(words)}...{Style.RESET_ALL}")
        scraper_by_name = {
            singular: (extract_multiple, singular)
            for extract_multiple, singular, _ in scrapers.values()
        }
        for word in words:
            candidates = lookup_word_candidates(word, config)
            if candidates is None:
                continue

            normalized_verb = normalize_verb_input(word)
            if (
                normalized_verb != word
                and not any(candidate["type"] == "verb" for candidate in candidates)
            ):
                normalized_candidates = lookup_word_candidates(normalized_verb, config)
                if normalized_candidates:
                    candidates.extend(
                        candidate
                        for candidate in normalized_candidates
                        if candidate["type"] == "verb"
                    )

            if not candidates:
                print(f"{Fore.RED}❌ No matching entry found for: {word}{Style.RESET_ALL}")
                continue

            for candidate in candidates:
                extract_multiple, singular = scraper_by_name[candidate["type"]]
                lookup_word = candidate["word"]
                word_data = extract_multiple([lookup_word], config).get(lookup_word)
                if word_data:
                    entry_label = (
                        f"{word} [{lookup_word}]" if lookup_word != word else word
                    )
                    print(
                        f"{Fore.GREEN}✅ Adding card for the {singular}: "
                        f"{entry_label}{Style.RESET_ALL}"
                    )
                    add_card_to_anki(word_data, config)
                else:
                    print(f"{Fore.RED}❌ No information found for the {singular}: {word}{Style.RESET_ALL}")
    
    print("\n")
    print(f"{Fore.BLUE}📚 Enjoy your language learning journey!{Style.RESET_ALL}")
    
    print(f"\n{Fore.CYAN}★ Enjoying VerbForm? Show your support!")
    print(f"✨ Star us on GitHub: {Fore.WHITE}{config.GITHUB_URL}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}🐛 Found a bug? Open an issue: {Fore.WHITE}{config.ISSUES_URL}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}🤝 Want to contribute? PRs welcome at: {Fore.WHITE}{config.GITHUB_URL}/pulls{Style.RESET_ALL}")
    print("\n")
    print(f"{Fore.CYAN}🌟 Spread the word! Share VerbForm with your friends!{Style.RESET_ALL}")
    print("\n")

if __name__ == "__main__":
    main()