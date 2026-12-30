"""Read institutional IDs from the official detailed vote list, not fuzzy names."""
import re
import unicodedata
from collections import Counter
from urllib.parse import urljoin

from .html import _Node, _Tree, _ancestors, _inert

HEADINGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
MAX_DOCUMENT_BYTES = 10 * 1024 * 1024
COUNT_PATTERNS = {
    'voters': [r'Nombre de votants\s*:\s*(\d+)', r'(\d+)\s+votants'],
    'expressed': [r'Nombre de suffrages exprimés\s*:\s*(\d+)', r'(\d+)\s+suffrages exprimés'],
    'for': [r"Pour l'adoption\s*:\s*(\d+)", r'(\d+)\s+pour'],
    'against': [r'Contre\s*:\s*(\d+)', r'(\d+)\s+contre'],
    'abstention': [r'Abstentions?\s*:\s*(\d+)', r'(\d+)\s+abstentions?'],
}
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


def _vote_label(text):
    text = normalize(text).rstrip(' :;.,')
    count = re.search(r'(?:\(\s*([0-9]+)\s*\)|[ :]+([0-9]+))$', text)
    if count:
        text = text[:count.start()].rstrip(' :;.,')
    vote_word = len(text) <= 80 and re.search(r"\b(pour|contre|abstentions?|votants?|votes?)\b", text)
    return _CATEGORIES.get(text), int(count[1] or count[2]) if count else None, bool(vote_word)


def vote_category(text):
    return _vote_label(text)[0]


def _nominal_nodes(node):
    """Lire le texte dans l'ordre, sans relire un titre ni le contenu d'un lien."""
    if _inert(node) or 'hidden' in node.attrs:
        return
    strict = node.attrs.get('role') == 'heading' or (
        node.tag == 'p' and any(c.tag in {'b', 'strong'} and not _inert(c) for c in node.descendants()))
    if node.tag == 'section':
        yield node, False
    elif node.tag in HEADINGS:
        yield node, strict
        return
    elif strict:
        if not any('hidden' in c.attrs or (c.tag == 'a' and not SENATOR_PROFILE.fullmatch(c.attrs.get('href') or ''))
                   for c in node.descendants()):
            yield node, strict
            return
    elif node.tag == 'a' or all(c.tag in {'b', 'strong', 'span', 'em', 'i'} and not c.children
                                and 'hidden' not in c.attrs for c in node.children):
        yield node, False
        return
    start, fragment = node.start, None
    for part in node.parts:
        if isinstance(part, str):
            if part.strip():
                # Texte nu entre deux éléments : conserver sa position pour la preuve.
                if fragment is None:
                    fragment = _Node('text', [], node, start)
                fragment.parts.append(part)
            continue
        if fragment:
            fragment.end = part.start
            yield fragment, False
            fragment = None
        yield from _nominal_nodes(part)
        start = part.end
    if fragment:
        fragment.end = node.end
        yield fragment, False


def _check_totals(tree, rows):
    """Les listes nominatives doivent retrouver les totaux publiés sur la même page."""
    result = next((n for n in tree.nodes if n.tag in HEADINGS and not _inert(n)
                   and normalize(n.text()) == 'resultat du scrutin'), None)
    if not result:
        return
    end = next((n.start for n in tree.nodes if n.tag in HEADINGS and n.start > result.start and n.tag <= result.tag), None)
    found = Counter(category for _, category, _, _ in rows)
    for category in ('for', 'against', 'abstention'):
        totals = {int(m[1]) for n in tree.nodes
                  if n.tag in {'div', 'p', 'li', 'td'} and n.start > result.start and (end is None or n.start < end)
                  and not _inert(n) and len(n.text()) < 90
                  for pattern in COUNT_PATTERNS[category] if (m := re.fullmatch(pattern, n.text(), re.IGNORECASE))}
        if totals and totals != {found[category]}:
            raise ValueError('senate_nominal_total_mismatch')


def nominal_rows(tree):
    """Conserve les nœuds du profil et de sa rubrique pour la provenance."""
    rows, seen = [], set()
    heading = category = section = expected = None
    ambiguous = False
    for node, strict in _nominal_nodes(tree.root):
        tag = node.tag
        if tag != 'a':
            explicit = tag in HEADINGS or tag == 'section' or strict
            # Les récapitulatifs avant la liste détaillée contiennent aussi des décomptes.
            if not (rows or category or explicit):
                continue
            label, count, vote_word = _vote_label(node.text() if tag != 'section' else '')
            if not (explicit or label or vote_word):
                continue
            if expected is not None and len(rows) != expected:
                raise ValueError('senate_heading_count_mismatch')
            if tag == 'section':
                ambiguous = bool(rows or category)
                heading = category = expected = None
                continue
            heading, category, expected = node, None, None
            if any(child.tag == 'a' and not _inert(child) and SENATOR_PROFILE.fullmatch(child.attrs.get('href') or '')
                   for child in node.descendants()):
                if strict or node.end <= node.start:
                    raise ValueError('senate_detailed_list_missing')
                ambiguous = False
                continue
            if node.end > node.start:
                category = label
            if category:
                section = next((p for p in _ancestors(node) if p.tag == 'section'), None)
                if count is not None:
                    expected = len(rows) + count
            ambiguous = strict or vote_word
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
    if rows:
        _check_totals(tree, rows)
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
