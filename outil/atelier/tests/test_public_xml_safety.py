"""Public snapshot safety regression, 2026-12-26; entirely synthetic XML."""
from django.test import SimpleTestCase
from defusedxml.common import DefusedXmlException
from atelier.services.feeds.official_formats import _parse_syceron_xml, _parse_akn_xml
from atelier.services.feeds.adapters import parse_rss_items
from atelier.services.speech.fetchers import _parse_feed_xml


class XMLSafetyTests(SimpleTestCase):
    def test_all_parsers_reject_dtd(self):
        data = b'<!DOCTYPE root [<!ENTITY fixture "synthetic">]><root>&fixture;</root>'
        for parser in (_parse_syceron_xml, _parse_akn_xml, parse_rss_items, _parse_feed_xml):
            with self.subTest(parser=parser.__name__), self.assertRaises(DefusedXmlException):
                parser(data)

    def test_normal_empty_documents_remain_supported(self):
        for parser in (_parse_syceron_xml, _parse_akn_xml, parse_rss_items, _parse_feed_xml):
            with self.subTest(parser=parser.__name__):
                self.assertEqual(parser(b'<root/>'), [])
from django.test import TestCase, override_settings

class PrivateSurfaceTests(TestCase):
    @override_settings(DV_ENV='production', SECURE_SSL_REDIRECT=False)
    def test_anonymous_production_health_is_minimal(self):
        response = self.client.get('/sante/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})

    def test_internal_api_requires_login(self):
        for path in ('/api/explain/', '/api/feeds/coverage/'):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 302)

class StandaloneProbeTests(SimpleTestCase):
    def test_unqualified_probes_fail_before_network(self):
        from scripts.build002_live_checks import probe
        self.assertEqual(probe('https://example.invalid/')['error'], 'unqualified_probe')


class AuthenticatedDiagnosticTests(TestCase):
    def login_as(self, role):
        from django.contrib.auth import get_user_model
        from atelier.models import UserProfile

        user = get_user_model().objects.create_user(username=role)
        UserProfile.objects.create(user=user, role=role, active=True, is_test_identity=True, must_change_password=False)
        self.client.force_login(user)

    def test_collector_denied_diagnostic_apis_reviewer_admitted(self):
        from atelier.models import UserProfile

        for role, status in ((UserProfile.Role.COLLECTOR, 403), (UserProfile.Role.REVIEWER, 200)):
            self.login_as(role)
            for path in ("/api/explain/", "/api/feeds/coverage/"):
                with self.subTest(role=role, path=path):
                    self.assertEqual(self.client.get(path).status_code, status)

    @override_settings(DV_ENV="private", SECURE_SSL_REDIRECT=False)
    def test_authenticated_private_health_has_details(self):
        from atelier.models import UserProfile

        self.login_as(UserProfile.Role.REVIEWER)
        response = self.client.get("/sante/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("feeds_freshness", response.json())


class ManualProbeRedirectTests(SimpleTestCase):
    def test_redirect_not_followed(self):
        from scripts.build002_live_checks import _NoRedirect

        redirect = _NoRedirect().redirect_request(None, None, 302, "redirect", {}, "https://example.invalid/")
        self.assertIsNone(redirect)
