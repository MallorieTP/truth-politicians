"""Régressions sur décomptes partiels et rubriques nominales fictives."""
from copy import deepcopy
from unittest import TestCase

from django.core.exceptions import ValidationError
from django.utils import timezone

from atelier.models import Person, VoteObservation
from atelier.services.catalogue import official_fields
from atelier.services.contracts import validate_semantic_envelope
from atelier.services.factual_checks import counts_check
from atelier.services.parsers.senate_nominal import parse_nominal
from atelier.services.provenance import _html_records
from atelier.services.publication import authorize_and_queue, evaluate_revision
from atelier.tests.support import AtelierTestCase


def ballot(**values):
    counts = {
        key: ({"state": "known", "value": values[key]} if key in values
              else {"state": "unknown", "value": None, "reason": "non fourni"})
        for key in ("registered", "voters", "expressed", "for", "against", "abstention")
    }
    return {"procedure": "scrutin public", "institution": "Sénat", "counts": counts}


class PartialCountTests(TestCase):
    def test_impossible_bounds(self):
        for values in (
            {"for": 3, "expressed": 2},
            {"against": 1, "expressed": 0},
            {"for": 2, "against": 2, "voters": 3},
            {"against": 2, "abstention": 1, "voters": 2},
            {"abstention": 1, "voters": 0},
            {"voters": 2, "registered": 1},
            {"expressed": 2, "registered": 1},
            {"for": 2, "against": 1, "abstention": 1, "registered": 3},
            {"for": 1, "against": 1, "expressed": 3},
            {"expressed": 2, "abstention": 1, "voters": 2},
        ):
            with self.subTest(values=values):
                self.assertFalse(counts_check(ballot(**values))[0])

    def test_compatible_bounds_and_unknown_states_are_preserved(self):
        for values in (
            {},
            {"registered": 0, "voters": 0, "expressed": 0, "for": 0},
            {"for": 1, "expressed": 2, "abstention": 1, "voters": 3},
            {"against": 2, "abstention": 1, "registered": 3},
            {"for": 1, "against": 1, "expressed": 2, "abstention": 0, "voters": 3, "registered": 4},
        ):
            with self.subTest(values=values):
                payload = ballot(**values)
                if "against" not in values:
                    payload["counts"]["against"]["state"] = "unavailable"
                if "registered" not in values:
                    payload["counts"]["registered"]["state"] = "not_applicable"
                before = deepcopy(payload)
                self.assertTrue(counts_check(payload)[0])
                self.assertEqual(payload, before)

    def test_assembly_and_invalid_counts(self):
        payload = ballot(against=2, voters=1)
        payload["institution"] = "Assemblée nationale"
        self.assertFalse(counts_check(payload)[0])
        for invalid in (True, -1):
            self.assertEqual(counts_check(ballot(voters=invalid)), (False, "count_value_invalid"))


def profile(number):
    return f'<a href="/senateur/fictif_{number:05d}a.html">Fictif {number}</a>'


class SenateHeadingTests(TestCase):
    def test_heading_variants_and_official_absolute_link(self):
        for heading in ("<p><b>Contre</b></p>", "<p><strong>Contre</strong></p>",
                        '<div role="heading">Contre</div>', "<h3>Ont voté contre <span>(1)</span></h3>",
                        "</section><section><p><b>Contre</b></p>"):
            with self.subTest(heading=heading):
                self.assert_votes("<section><h3>Pour</h3>" + profile(1) + heading + profile(2) + "</section>",
                                  [("00001a", "for"), ("00002a", "against")])
        absolute = profile(2).replace('href="/', 'href="https://www.senat.fr/')
        self.assert_votes("<h3>Pour</h3>" + profile(1) + absolute, [("00001a", "for"), ("00002a", "for")])

    def test_vote_text_between_profiles_changes_or_invalidates_the_heading(self):
        prefix = "<h3>Pour</h3>" + profile(1)
        changed = [("00001a", "for"), ("00002a", "against")]
        for tag in ("p", "div", "span", "dt", "li", "strong"):
            for label, expected in (("Contre", changed), ("Contre (1)", changed), ("Contre :", changed),
                                    ("Contre : 1", changed), ("Pour ou contre", []), ("Contre ?", [])):
                with self.subTest(tag=tag, label=label):
                    self.assert_votes(prefix + f"<{tag}>{label}</{tag}>" + profile(2), expected)
        self.assert_votes(prefix + " Contre : " + profile(2), changed)
        self.assert_votes(prefix + '<a href="#"><strong>Contre</strong></a>' + profile(2),
                          [("00001a", "for"), ("00002a", "for")])
        # Un bloc replié se lit comme les autres : les totaux de la page tranchent.
        self.assert_votes(prefix + "<div hidden><h3>Contre</h3>" + profile(2) + "</div>", changed)

    def test_heading_holding_a_link_still_changes_the_vote(self):
        self.assert_votes("<h3>Pour</h3>" + profile(1) + '<h3><a href="#liste">Contre</a></h3>' + profile(2),
                          [("00001a", "for"), ("00002a", "against")])

    def test_names_must_match_the_totals_published_on_the_page(self):
        def page(against):
            return ("<h2>Résultat du scrutin</h2><p>Pour l'adoption : 1</p>" + f"<p>Contre : {against}</p>"
                    "<h2>Analyse détaillée</h2><h3>Pour</h3>" + profile(1) + "<h3>Contre</h3>" + profile(2))
        self.assert_votes(page(1), [("00001a", "for"), ("00002a", "against")])
        # Un intertitre méconnu ou un élu oublié : la page entière est refusée.
        for data in (page(2), page(1).replace("<h3>Contre</h3>", "<h3>Pour</h3>"), page(1).replace("<h3>Contre</h3>", "")):
            with self.subTest(data=data):
                self.assertEqual(_html_records(data.encode()), [])
                with self.assertRaisesRegex(ValueError, "senate_nominal_total_mismatch"):
                    parse_nominal(data.encode())

    def test_invalid_list_never_returns_a_partial_vote(self):
        for tail in (profile(1), profile(2).removesuffix("</a>"), profile(2).replace(".html", ".ht"),
                     "<h3>Contre" + profile(2), "<p>Contre : 2</p>" + profile(2),
                     "<p><b>Contre</b> : " + profile(2) + "</p>",
                     "<h3>Pour (?)</h3>" + profile(2), "<p><span><b>Contre ?</b></span></p>" + profile(2),
                     "</section><section>" + profile(2), "<p><b>Pour ou contre</b></p>" + profile(2),
                     "<h3>Ont voté contre (2)</h3>" + profile(2), "<h3>Pour ou contre</h3>" + profile(2)):
            with self.subTest(tail=tail):
                data = ("<section><h3>Pour</h3>" + profile(1) + tail + "</section>").encode()
                self.assertEqual(_html_records(data), [])
                with self.assertRaises(ValueError):
                    parse_nominal(data)

    def assert_votes(self, html, expected):
        data = html.encode()
        records = _html_records(data)
        self.assertEqual([(r["institutional_id"].lower(), r["category"]) for r in records], expected)
        if expected:
            rows = parse_nominal(data)
            self.assertEqual([(r["institutional_ref"], r["category"]) for r in rows], expected)
        else:
            with self.assertRaisesRegex(ValueError, "senate_detailed_list_missing"):
                parse_nominal(data)

    def test_unknown_heading_stops_attribution_until_next_known_heading(self):
        for tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            with self.subTest(tag=tag):
                html = (profile(1) + "<h3>Ont voté pour</h3>" + profile(2)
                        + f"<{tag}>Pour information {profile(3)}</{tag}>" + profile(4)
                        + "<h4>Ont <em>voté</em> contre</h4>" + profile(5))
                self.assert_votes(html, [("00002a", "for"), ("00005a", "against")])

    def test_plain_unknown_heading_does_not_inherit_the_previous_vote(self):
        html = "<h3>Ont voté pour</h3>" + profile(1) + "<h3>Autres cas</h3>" + profile(2)
        self.assert_votes(html, [("00001a", "for")])

    def test_inert_content_cannot_establish_or_change_a_vote(self):
        for tag in ("template", "script", "style"):
            with self.subTest(tag=tag):
                self.assert_votes(f"<h3><{tag}>Pour</{tag}></h3>" + profile(1), [])
        hidden = "<template><h3>Contre</h3><template>" + profile(2) + "</template></template>"
        self.assert_votes("<h3>Pour</h3>" + hidden + profile(1), [("00001a", "for")])

    def test_exact_categories_only(self):
        for heading, category in (
            ("Pour", "for"), ("CONTRE", "against"),
            ("Abstention", "abstention"), ("Abstentions", "abstention"),
            ("N’ont pas pris part au vote", "non_voting"),
            ("N'a pas pris part au vote", "non_voting"),
            ("Non-votants", "non_voting"), ("Non&nbsp;votants", "non_voting"),
        ):
            with self.subTest(heading=heading):
                self.assert_votes(f"<h2>{heading}</h2>" + profile(1), [("00001a", category)])

    def test_unknown_only_or_unclosed_heading_has_no_vote(self):
        self.assert_votes("<h3>Pour ou contre</h3>" + profile(1), [])
        self.assert_votes("<h3>Pour</h3><h3>Contre" + profile(1), [])


class CatalogueVoteTests(AtelierTestCase):
    def qualified_document(self):
        doc = self.make_document()
        doc.source.qualified_at = timezone.now()
        doc.source.terms_url = "https://www.assemblee-nationale.fr/licence"
        doc.source.save()
        return doc

    def setUp(self):
        super().setUp()
        self.doc = self.qualified_document()
        self.scrutiny = self.make_scrutiny(self.doc, result_status="rejected")
        self.actor = Person.objects.create(stable_id="SYNTH:A", display_name="Exemple A")
        self.observe(self.actor, "pours", "for", self.doc)

    def observe(self, person, raw, category, doc):
        VoteObservation.objects.create(scrutiny=self.scrutiny, person=person, source_document=doc,
            source_category=raw, normalized_category=category, mapping_rule="assemblee-json-v2")

    def revision(self):
        payload = dict(official_fields(self.scrutiny), coverage=self.coverage(), themes=[])
        return self.make_revision(document=self.doc, data_scope="real", payload=payload)[1]

    def assert_refused(self, revision, reason):
        with self.assertRaisesMessage(ValidationError, reason):
            validate_semantic_envelope({"content_kind": "official_vote", "public": revision.public_payload,
                                        "source_versions": revision.source_snapshot})
        self.assertEqual(evaluate_revision(revision, "test").reason, reason)
        with self.assertRaisesMessage(ValidationError, reason):
            authorize_and_queue(revision, "test")

    def test_more_individual_votes_than_known_total(self):
        other = Person.objects.create(stable_id="SYNTH:B", display_name="Exemple B")
        self.observe(other, "Pour", "for", self.doc)
        self.assert_refused(self.revision(), "catalogue_counts_inconsistent")
        self.scrutiny.count_for = None
        self.scrutiny.save()
        self.assert_refused(self.revision(), "catalogue_counts_inconsistent")

    def test_contradictory_sources(self):
        self.observe(self.actor, "contres", "against", self.qualified_document())
        self.assert_refused(self.revision(), "catalogue_vote_conflict")

    def test_incompatible_source_category(self):
        for raw in ("contres", "Contre", "nonVotantsVolontaires", "indéterminé"):
            with self.subTest(raw=raw):
                VoteObservation.objects.filter(person=self.actor).update(source_category=raw)
                self.assert_refused(self.revision(), "catalogue_vote_category_invalid")

    def test_corroborating_sources_count_once(self):
        self.observe(self.actor, "Pour", "for", self.qualified_document())
        self.assertEqual(authorize_and_queue(self.revision(), "test").state, "pending")

    def test_published_labels_match_model_categories(self):
        for category, label in VoteObservation.Category.choices:
            with self.subTest(category=category):
                VoteObservation.objects.filter(person=self.actor).update(source_category=label,
                                                                        normalized_category=category)
                self.assertTrue(evaluate_revision(self.revision(), "test").allowed)

    def test_comparison_checks_catalogue_before_queue(self):
        self.scrutiny.voters = 1
        self.scrutiny.save()
        payload = self.payload("vote_comparison")
        payload["observations"][0].update(scrutin_id=self.scrutiny.stable_id, left_person_id=self.actor.stable_id,
            right_basis={"kind": "reference_category", "category": "for"},
            official_text_url=self.scrutiny.submitted_text.official_url, official_vote_url=self.scrutiny.official_vote_url)
        revision = self.make_revision("vote_comparison", document=self.doc, data_scope="real", payload=payload)[1]
        result = evaluate_revision(revision, "test")
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason, "catalogue_counts_inconsistent")

    def test_incomplete_catalogue_is_ineligible(self):
        payload = self.payload("official_vote")
        payload["catalogue"] = {"scrutinies": [ballot(voters=1, expressed=2)]}
        revision = self.make_revision(payload=payload)[1]
        self.assertFalse(evaluate_revision(revision, "test").allowed)
