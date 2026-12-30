"""Read institutional IDs from the official detailed vote list, not fuzzy names."""
import re
import unicodedata
from urllib.parse import urljoin

from .html import _Tree, _ancestors, _inert

HEADINGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
MAX_DOCUMENT_BYTES = 10 * 1024 * 1024
SENATOR_PROFILE = re.compile(r'(?:https://www\.senat\.fr)?/senateur/[a-z_]+(\d{5}[a-z])\.html')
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


def nominal_rows(tree):
    """Conserve les nœuds du profil et de sa rubrique pour la provenance."""
    rows, seen = [], set()
    heading = category = section = expected = None
    ambiguous = False
    for node in tree.nodes:
        tag = node.tag
        role = node.attrs.get('role') == 'heading'
        if tag not in HEADINGS and tag not in {'section', 'a', 'p'} and not role:
            continue
        if _inert(node):
            continue
        bold = tag == 'p' and any(child.tag in {'b', 'strong'} and not _inert(child)
                                  for child in node.descendants())
        if tag == 'p' and not (role or bold or vote_category(node.text())):
            continue
        if tag != 'a' or role:
            if expected is not None and len(rows) != expected:
                raise ValueError('senate_heading_count_mismatch')
            if tag == 'section':
                ambiguous = bool(rows or category)
                heading = category = expected = None
                continue
            heading, category, expected = node, None, None
            if any(child.tag == 'a' and not _inert(child) and SENATOR_PROFILE.fullmatch(child.attrs.get('href') or '')
                   for child in node.descendants()):
                if role or bold or node.end <= node.start:
                    raise ValueError('senate_detailed_list_missing')
                ambiguous = False
                continue
            text = normalize(node.text())
            count = re.search(r'\s*\(([0-9]+)\)$', text)
            if count:
                text = text[:count.start()]
            if node.end > node.start and (tag in {'h2', 'h3', 'h4'} or role or bold):
                category = _CATEGORIES.get(text)
            if category:
                section = next((p for p in _ancestors(node) if p.tag == 'section'), None)
                if count:
                    expected = len(rows) + int(count.group(1))
            ambiguous = role or bold or bool(re.search(r"\b(pour|contre|abstentions?|votants?|vote)\b", text))
            continue
        if heading and node.start < heading.end:
            continue
        href = node.attrs.get('href') or ''
        match = SENATOR_PROFILE.fullmatch(href)
        if not match:
            if category and '/senateur/' in href:
                raise ValueError('senate_invalid_profile')
            continue
        if not category:
            if ambiguous:
                raise ValueError('senate_detailed_list_missing')
            continue
        if section and section not in _ancestors(node):
            raise ValueError('senate_detailed_list_missing')
        if node.end <= node.start or not node.text():
            raise ValueError('senate_invalid_profile')
        ref = match.group(1)
        if ref in seen:
            raise ValueError('senate_duplicate_institutional_id')
        seen.add(ref)
        rows.append((ref, category, node, heading))
    if expected is not None and len(rows) != expected:
        raise ValueError('senate_heading_count_mismatch')
    return rows


def parse_nominal(data):
    if len(data) > MAX_DOCUMENT_BYTES:
        raise ValueError('senate_document_limit')
    rows = nominal_rows(_Tree(data.decode('utf-8-sig')))
    if not rows:
        raise ValueError('senate_detailed_list_missing')
    return [{'institutional_ref': ref, 'name': node.text(), 'category': category,
             'profile_url': urljoin('https://www.senat.fr', node.attrs['href'])}
            for ref, category, node, _ in rows]
