"""Read institutional IDs from the official detailed vote list, not fuzzy names."""
import re
import unicodedata
from html.parser import HTMLParser

HEADINGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
INERT_TAGS = frozenset({"script", "style", "template"})
SENATOR_PROFILE = re.compile(r'/senateur/[a-z_]+(\d{5}[a-z])\.html')
_CATEGORIES = {
    'pour': 'for', 'ont vote pour': 'for', 'contre': 'against', 'ont vote contre': 'against',
    'abstention': 'abstention', 'abstentions': 'abstention',
    "n'ont pas pris part au vote": 'non_voting', "n'a pas pris part au vote": 'non_voting',
    'non-votants': 'non_voting', 'non votants': 'non_voting',
}


def normalize(text):
    folded = text.casefold().replace("’", "'")
    plain = ''.join(c for c in unicodedata.normalize('NFKD', folded) if not unicodedata.combining(c))
    return ' '.join(plain.split())


def vote_category(text):
    return _CATEGORIES.get(normalize(text))


def heading_category(tag, text):
    # Tout titre clôt la rubrique précédente. Seuls ces niveaux ouvrent une liste.
    return vote_category(text) if tag in {"h2", "h3", "h4"} else None


class Nominal(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.heading = self.category = self.link = None
        self.heading_parts = []
        self.parts = []
        self.rows = []
        self.inert_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in INERT_TAGS:
            self.inert_depth += 1
        if self.inert_depth:
            return
        if tag in HEADINGS:
            self.category = self.link = None
            self.heading = tag
            self.heading_parts = []
        elif tag == 'a' and self.category:
            href = dict(attrs).get('href') or ''
            match = SENATOR_PROFILE.fullmatch(href)
            self.link = (match.group(1), href) if match else None
            self.parts = []

    def handle_data(self, data):
        if self.inert_depth:
            return
        if self.heading:
            self.heading_parts.append(data)
        if self.link:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if self.inert_depth:
            if tag in INERT_TAGS:
                self.inert_depth -= 1
            return
        if tag == self.heading:
            self.category = heading_category(tag, ' '.join(self.heading_parts))
            self.heading = None
        if tag == 'a' and self.link:
            ref, href = self.link
            self.rows.append({'institutional_ref': ref, 'name': ' '.join(''.join(self.parts).split()),
                              'category': self.category, 'profile_url': 'https://www.senat.fr' + href})
            self.link = None


def parse_nominal(data):
    if len(data) > 10 * 1024 * 1024:
        raise ValueError('senate_document_limit')
    parser = Nominal()
    parser.feed(data.decode('utf-8-sig'))
    ids = [r['institutional_ref'] for r in parser.rows]
    if not ids:
        raise ValueError('senate_detailed_list_missing')
    if len(set(ids)) != len(ids):
        raise ValueError('senate_duplicate_institutional_id')
    return parser.rows
