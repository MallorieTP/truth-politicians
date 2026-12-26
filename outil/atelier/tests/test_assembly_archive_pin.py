import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import zipfile

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from atelier.models import Person, VoteObservation, AffiliationObservation
from atelier.services.archive_pin import read_pinned_archive
from atelier.services.assembly_expansion import expand_materialized_votes
from atelier.services.collector import UnsafeArchive
from atelier.services.parsers.assembly import iter_archive_records
from atelier.tests.support import AtelierTestCase


class SnapshotPinTests(SimpleTestCase):
    def test_limit_mismatch_or_missing_file(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.zip"
            path.write_bytes(b"0123456789")
            with patch("atelier.services.archive_pin.MAX_COMPRESSED_BYTES", 8):
                with self.assertRaisesMessage(ValidationError, "assembly_archive_compressed_limit"):
                    read_pinned_archive(path, hashlib.sha256(path.read_bytes()).hexdigest())
            with self.assertRaisesMessage(ValidationError, "assembly_archive_not_pinned"):
                read_pinned_archive(path, "0"*64)
            with self.assertRaisesMessage(ValidationError, "assembly_archive_read_failed"):
                read_pinned_archive(path.with_name("missing.zip"), "0"*64)

    def test_changed_handle_metadata_refuses_even_if_hash_matches(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.zip"
            path.write_bytes(b"synthetic")
            with patch("atelier.services.archive_pin._fingerprint", side_effect=[(1,2,9,3,4),(1,2,9,3,5)]):
                with self.assertRaisesMessage(ValidationError, "assembly_archive_changed_during_read"):
                    read_pinned_archive(path, hashlib.sha256(path.read_bytes()).hexdigest())

    def test_bytes_are_immutable_and_bad_zip_refused(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.zip"
            path.write_bytes(b"not-a-zip")
            snapshot = read_pinned_archive(path, hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertIs(type(snapshot), bytes)
            with self.assertRaisesMessage(UnsafeArchive, "bad_zip"):
                list(iter_archive_records(snapshot))

    def test_same_open_archive_inspection_refuses_bad_member(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("../fixture.json", "{}")
            snapshot = read_pinned_archive(path, hashlib.sha256(path.read_bytes()).hexdigest())
            with self.assertRaisesMessage(UnsafeArchive, "path_traversal"):
                list(iter_archive_records(snapshot))


class SnapshotImportTests(AtelierTestCase):
    def _raw(self, scrutiny, category="pours"):
        return {"numero":scrutiny.source_identifier, "legislature":scrutiny.legislature,
                "dateScrutin":scrutiny.occurred_on.isoformat(), "titre":scrutiny.official_title,
                "uid":"VTAN-SYNTHETIC", "ventilationVotes":{"organe":{"groupes":{"groupe":{
                "organeRef":"SYNTHETIC-GROUP", "vote":{"decompteNominatif":{category:{"votant":{
                "acteurRef":"SYNTHETIC-PERSON", "mandatRef":"UNVERIFIED-MANDATE"}}}}}}}}}

    def _zip(self, path, raw, extra=None):
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("a.json", json.dumps(raw))
            if extra is not None:
                archive.writestr("z.json", extra)

    def test_source_path_replaced_between_pin_and_parser_cannot_change_observation(self):
        doc=self.make_document()
        scrutiny=self.make_scrutiny(doc)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"original.zip"
            self._zip(path, self._raw(scrutiny))
            original=path.read_bytes()
            doc.sha256=hashlib.sha256(original).hexdigest()
            doc.save()
            def replace_before_parse(snapshot):
                self.assertIs(type(snapshot), bytes)
                self.assertEqual(snapshot, original)
                self._zip(path, self._raw(scrutiny, "contres"))
                self.assertNotEqual(path.read_bytes(), snapshot)
                return iter_archive_records(snapshot)
            with patch("atelier.services.assembly_expansion.iter_archive_records", side_effect=replace_before_parse):
                self.assertEqual(expand_materialized_votes(doc, path)["observations_added"],1)
            vote=VoteObservation.objects.get()
            self.assertEqual(vote.normalized_category,"for")
            self.assertIsNone(vote.mandate_id)
            self.assertEqual(vote.source_document.sha256, doc.sha256)
            with self.assertRaisesMessage(ValidationError,"assembly_archive_not_pinned"):
                expand_materialized_votes(doc,path)
            vote.refresh_from_db()
            self.assertEqual(vote.normalized_category,"for")

    def test_parse_error_rolls_back_first_valid_member(self):
        doc=self.make_document()
        scrutiny=self.make_scrutiny(doc)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"invalid-second.zip"
            self._zip(path,self._raw(scrutiny),"{")
            doc.sha256=hashlib.sha256(path.read_bytes()).hexdigest()
            doc.save()
            with self.assertRaises(json.JSONDecodeError):
                expand_materialized_votes(doc,path)
            self.assertFalse(VoteObservation.objects.exists())
            self.assertFalse(Person.objects.exists())
            self.assertFalse(AffiliationObservation.objects.exists())
