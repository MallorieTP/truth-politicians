"""Arbre HTML avec positions dans le document source."""
import re
import unicodedata
from html.parser import HTMLParser

INERT_TAGS = frozenset({"script", "style", "template"})


def _text(value):
    return ' '.join(unicodedata.normalize('NFC', str(value)).split())


class _Node:
    def __init__(self, tag, attrs, parent, start=0):
        self.tag, self.attrs, self.parent, self.start = tag, dict(attrs), parent, start
        self.end = start
        self.children = []
        self.parts = []

    def text(self):
        return _text(' '.join(x if isinstance(x, str) else x.text() for x in self.parts))

    def descendants(self):
        for child in self.children:
            yield child
            yield from child.descendants()


class _Tree(HTMLParser):
    VOID = frozenset({'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'})

    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.original = text
        self.lines = [0]
        self.lines.extend(m.end() for m in re.finditer('\n', text))
        self.root = _Node('root', [], None)
        self.stack, self.nodes = [self.root], []
        self.feed(text)
        self.close()

    def _position(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_starttag(self, tag, attrs):
        node = _Node(tag, attrs, self.stack[-1], self._position())
        self.stack[-1].children.append(node)
        self.stack[-1].parts.append(node)
        self.nodes.append(node)
        if tag not in self.VOID:
            self.stack.append(node)
        else:
            node.end = node.start + len(self.get_starttag_text())

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                node = self.stack[index]
                node.end = self._position() + len(tag) + 3
                self.stack = self.stack[:index]
                break

    def handle_data(self, data):
        if not any(n.tag in INERT_TAGS for n in self.stack):
            self.stack[-1].parts.append(data)


def _ancestors(node):
    while node:
        yield node
        node = node.parent


def _inert(node):
    return any(parent.tag in INERT_TAGS for parent in _ancestors(node))
