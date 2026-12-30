"""Données fictives pour les parcours BUILD-002, sans dépôt de fichiers dans les sources."""
import json
import zipfile
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


@contextmanager
def feed_files(items_by_feed):
    with TemporaryDirectory() as directory:
        root = Path(directory)
        for feed, items in items_by_feed.items():
            (root / f"{feed.lower()}.json").write_text(json.dumps({"items": items}), encoding="utf-8")
        with patch("atelier.services.feeds.adapters.FIXTURE_ROOT", root):
            yield


DETAIL_URL = "https://www.elysee.fr/recette/2099/01/01/discours-fictif"
DETAIL_INDEX = f'<html><body><a href="{DETAIL_URL}">Discours fictif</a></body></html>'.encode()
DETAIL_HTML = (
    '<html><body><div data-author="Oratrice fictive">'
    '<p data-speech="1">Notre atelier de simulation renforce la transparence budgétaire nationale.</p>'
    '</div></body></html>'
)


@contextmanager
def detail_files():
    with TemporaryDirectory() as directory:
        root = Path(directory)
        # Nom neutre pour exclure une résolution par similarité avec l’URL.
        (root / "URL_MAP.json").write_text(json.dumps({DETAIL_URL: "page.html"}), encoding="utf-8")
        (root / "page.html").write_text(DETAIL_HTML, encoding="utf-8")
        with patch("atelier.services.feeds.detail_fetch.DETAIL_FIXTURE_ROOT", root):
            yield


def actors_zip(n: int) -> bytes:
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for i in range(1, n + 1):
            payload = {
                "acteur": {
                    "uid": {"#text": f"PA{i:06d}"},
                    "etatCivil": {"ident": {"prenom": f"P{i}", "nom": f"N{i}"}},
                }
            }
            zf.writestr(f"json/acteur/PA{i:06d}.json", json.dumps(payload, ensure_ascii=False))
    return buf.getvalue()


def syceron_xml(number=1):
    return (
        f"<compteRendu><uid>SYNTH{number}</uid><paragraphe>"
        "<orateurs><orateur><nom>Orateur fictif</nom></orateur></orateurs>"
        f"<texte>La simulation {number} renforce la transparence budgétaire nationale.</texte>"
        "</paragraphe></compteRendu>"
    ).encode()


def zip_members(members):
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, content in members.items():
            archive.writestr(name, content)
    return buf.getvalue()
