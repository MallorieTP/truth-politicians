from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, json, zipfile

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from atelier.models import VoteObservation
from atelier.services.assembly_expansion import expand_materialized_votes
from atelier.services.parsers.assembly import find_vote_observation
from atelier.services.thematic_comparisons import compare_declaration
from atelier.tests import test_thematic_comparisons
from atelier.tests.support import AtelierTestCase


def record(voter, correction=...):
    result={"uid":"VTANR5L16V123","numero":"123","legislature":"16","dateScrutin":"2024-01-01","titre":"FICTIF",
            "ventilationVotes":{"organe":{"groupes":{"groupe":{"organeRef":"SYNTH-GROUP","vote":{"decompteNominatif":{"pours":{"votant":voter}}}}}}}}
    if correction is not ...:result["miseAuPoint"]=correction
    return result


class DelegationParserTests(SimpleTestCase):
    def test_exact_true_false_and_unknown(self):
        for value, expected in ((True,True),("true",True),(False,False),("false",False),(None,None),("TRUE",None),(1,None)):
            voter={"acteurRef":"SYNTH-PERSON","mandatRef":"SYNTH-MANDATE","parDelegation":value}
            annotations=find_vote_observation(record(voter,None),"SYNTH-PERSON")["source_annotations"]
            self.assertIs(annotations["delegated"],expected)
            self.assertEqual(annotations["rectification_state"],"source_field_null")
            self.assertEqual(annotations["mandate_ref"],"SYNTH-MANDATE")
        unknown=find_vote_observation(record({"acteurRef":"SYNTH-PERSON"}),"SYNTH-PERSON")["source_annotations"]
        self.assertIsNone(unknown["delegated"]); self.assertEqual(unknown["rectification_state"],"unknown")

    def test_rectification_entry_not_vote_override(self):
        actor={"acteurRef":"SYNTH-PERSON","mandatRef":"M"}
        raw=record(actor,{"contres":{"votant":[actor,{"acteurRef":"OTHER"}]},"dysfonctionnement":{"pour":{"votant":actor}}})
        obs=find_vote_observation(raw,"SYNTH-PERSON")
        self.assertEqual(obs["normalized_category"],"for")
        annotations=obs["source_annotations"]
        self.assertEqual(annotations["rectification_state"],"actor_entry_reported")
        self.assertEqual({e["kind"] for e in annotations["rectification_entries"]},{"mise_au_point","dysfonctionnement"})
        self.assertEqual({e["normalized_category"] for e in annotations["rectification_entries"]},{"for","against"})
        no_actor=find_vote_observation(record(actor,{"contres":{"votant":{"acteurRef":"OTHER"}}}),"SYNTH-PERSON")["source_annotations"]
        self.assertEqual(no_actor["rectification_state"],"field_non_null_not_qualified")
        self.assertEqual(no_actor["rectification_entries"],[])


@override_settings(DV_ENV="test", DV_NETWORK_MODE="disabled")
class DelegationStorageTests(AtelierTestCase):
    def test_pinned_reimport_enriches_unknown_and_refuses_conflict(self):
        doc=self.make_document()
        scrutiny=self.make_scrutiny(doc,source_identifier="123")
        raw=record({"acteurRef":"SYNTH-PERSON","mandatRef":"SYNTH-MANDATE","parDelegation":"true"},None)
        raw["titre"]=scrutiny.official_title
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"fixture.zip"
            with zipfile.ZipFile(path,"w") as archive:archive.writestr("fixture.json",json.dumps(raw))
            doc.sha256=hashlib.sha256(path.read_bytes()).hexdigest();doc.save()
            expand_materialized_votes(doc,path)
            item=VoteObservation.objects.get(); self.assertIs(item.source_annotations["delegated"],True)
            self.assertEqual(item.source_annotations["mandate_ref"],"SYNTH-MANDATE")
            self.assertIsNone(item.mandate_id)
            VoteObservation.objects.filter(pk=item.pk).update(source_annotations={})
            item.refresh_from_db();self.assertEqual(item.source_annotations,{})
            self.assertEqual(expand_materialized_votes(doc,path)["observations_added"],0)
            item.refresh_from_db();self.assertIs(item.source_annotations["delegated"],True)
            altered=deepcopy(item.source_annotations);altered["delegated"]=False
            VoteObservation.objects.filter(pk=item.pk).update(source_annotations=altered)
            with self.assertRaisesMessage(ValidationError,"assembly_existing_vote_annotations_conflict"):
                expand_materialized_votes(doc,path)
            item.refresh_from_db();self.assertIs(item.source_annotations["delegated"],False)

    def test_internal_comparison_keeps_versioned_source_annotation(self):
        declaration,_,scrutiny,_=test_thematic_comparisons.ThematicComparisonTests.make_chain(self)
        item=VoteObservation.objects.get(scrutiny=scrutiny)
        legacy=compare_declaration(declaration_id=declaration.pk)
        self.assertIsNone(legacy["rows"][0]["vote"]["sources"][0]["source_annotations"]["delegated"])
        item.source_annotations=find_vote_observation(record({"acteurRef":"SYNTH-PERSON","mandatRef":"M","parDelegation":"true"},None),"SYNTH-PERSON")["source_annotations"]
        item.full_clean();item.save()
        row=compare_declaration(declaration_id=declaration.pk)["rows"][0]
        source=row["vote"]["sources"][0]
        self.assertIs(source["source_annotations"]["delegated"],True)
        self.assertEqual(source["source_annotations"]["rectification_state"],"source_field_null")
        self.assertEqual(source["sha256"],item.source_document.sha256)
        self.assertEqual(row["vote"]["category"],"for")
        self.assertIn("ne prouve pas une présence physique",row["conclusion"]["explanation"])
        self.client.force_login(self.make_user())
        res=self.client.get(reverse("thematic_comparisons")+"?mode=speech&declaration="+str(declaration.pk))
        self.assertContains(res,"jamais une preuve de présence physique")
        self.assertContains(res,"délégation indiquée")
        voter={"acteurRef":"SYNTH-PERSON","mandatRef":"M"}
        item.source_annotations=find_vote_observation(record(voter,{"contres":{"votant":voter}}),"SYNTH-PERSON")["source_annotations"]
        item.full_clean();item.save()
        row=compare_declaration(declaration_id=declaration.pk)["rows"][0]
        self.assertEqual(row["vote"]["category"],"for")
        self.assertEqual(row["conclusion"]["code"],"inconclusive")
        self.assertEqual(row["vote"]["sources"][0]["source_annotations"]["rectification_entries"][0]["normalized_category"],"against")
