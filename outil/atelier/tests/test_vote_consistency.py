"""Régressions sur décomptes partiels et rubriques nominales fictives."""
from copy import deepcopy
from unittest import TestCase

from atelier.services.factual_checks import counts_check
from atelier.services.parsers.senate_nominal import parse_nominal
from atelier.services.provenance import _html_records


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
