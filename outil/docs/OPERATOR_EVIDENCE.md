# Guide opérateur et preuves / Operator and evidence guide

## 1. Évaluation locale / Local evaluation

Truth Politicians est le moteur et son atelier privé : collecte, normalisation,
recherche, comparaison documentée, revue, export. Il ne contient pas de site
éditorial. Évaluer dans un répertoire et une base neufs. Suivre d'abord
[l'installation](../README.md) ou [Docker](../deploy/docker/README.md).
Le réseau applicatif et les envois sont désactivés pour l'évaluation ; cela
n'équivaut pas à une isolation du système d'exploitation.

With the Python 3.12 environment activated, run from the `outil/` directory.
These checks use synthetic data and a test database, not the operator's data.
Use a fresh local runtime, not an existing installation. They do not retrieve
an online corpus.

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python -m unittest discover -s tests -p 'test_*.py'
python manage.py test atelier.tests.test_public_tool_configuration atelier.tests.test_evidence_vault atelier.tests.test_public_xml_safety atelier.tests.test_assembly_vote_annotations atelier.tests.test_assembly_archive_pin
```

On PowerShell, activate the isolated environment or substitute
`.\.venv\Scripts\python.exe` for `python`. Use the platform-specific lock
listed in the installation guide. The tests exercise only the covered
fixtures and are not an empirical accuracy or complete-corpus measurement.

## 2. Parcours documentaire / Evidence workflow

| Étape / Step | Ce qui doit rester distinct / What to preserve |
|---|---|
| Source | Producer, origin, capture date, rights qualification, version and SHA-256; a captured hash is not publisher authentication. |
| Déclaration / Statement | Exact passage, date, speaker and represented entity, context and conditional wording. |
| Mesure / Measure | Precise effect and relevant text version; a programme, amendment and final law are not interchangeable. |
| Scrutin / Vote event | Institution, legislature, unique source identifier, event date, procedural object and authority for the text-event link. A reused display number cannot identify another legislature. |
| Observation nominative / Nominative evidence | Recorded category from the exact source, identity and affiliation observed at the event, applicable annotation and unresolved gaps. |
| Revue / Review | Versioned relationship, evidence coverage, reservations and authorized human decisions; no inferred group vote or political rating. |
| Export | Only a reviewed and eligible snapshot under the exact receiver contract; an export or receipt is not itself publication. |

L'atelier propose les deux sens dans `/parole-et-votes/` : déclaration vers
mesure vers scrutin, ou mesure vers déclaration et scrutin. Les propositions
lexicales ne créent pas un lien qualifié. La page de qualification
`/parole-et-votes/qualifier/` est réservée aux rôles autorisés, et la création
d'une relation ne constitue pas une revue éditoriale finale. Les états
`inconclusive` et non comparables sont des résultats utiles. Ne pas combler
les données manquantes avec une majorité de groupe.

English: retain the source chain above; use the same test and review criteria
for every actor. A later statement can be compared with a prior observed vote
when version and object match, not automatically treated as a broken promise.
A collective declaration does not establish an individual's vote.
See the [comparison method](COMPARATEUR_PAROLE_VOTES.md).

## 3. Vote enregistré, délégation, mise au point / Recorded vote, delegation and correction

The internal comparison evidence includes the original recorded category,
plus `source_annotations` linked to the source version. The annotation
contract is `assemblee-vote-annotations-v1`; migration 0038 introduces the
optional JSON field. Legacy empty annotations are unknown, not false.

| Field / Champ | Interprétation sûre / Safe interpretation |
|---|---|
| `delegated: true` | La source indique une délégation / source reports delegation. |
| `delegated: false` | La source indique non délégué / source reports not delegated; still not proof of physical presence. |
| `delegated: null` | Inconnu / unknown. Never infer absence or presence. |
| `rectification_state: unknown` | No qualified information in the annotation. |
| `source_field_null` | The exact source version contains a null field, not evidence that no correction ever existed. |
| `field_non_null_not_qualified` | A non-null field is not qualified for this actor; do not infer a direction. |
| `actor_entry_reported` | One or more targeted entries are reported; review them separately. |

Fictitious example of the annotation object only (not a receiver payload):

```json
{
  "format": "assemblee-vote-annotations-v1",
  "delegated": true,
  "rectification_state": "actor_entry_reported",
  "rectification_entries": [
    {
      "kind": "mise_au_point",
      "source_category": "contres",
      "normalized_category": "against",
      "mandate_ref": "SYNTH-MANDATE"
    }
  ],
  "mandate_ref": "SYNTH-MANDATE",
  "group_ref": "SYNTH-GROUP"
}
```

If the synthetic recorded category outside this object is `for`, it remains
`for`. Display the targeted correction as a separate reported item, not as
a changed official count or a reconstructed personal intention. The engine
makes this directional comparison inconclusive. The raw group and mandate
references are not in themselves a resolved mandate or historical membership.
Never present an inferred vote, missing vote entry or non-nominative result
as abstention, opposition or personal presence.

FR : afficher d'abord la catégorie nominative enregistrée, puis la
délégation et la mise au point signalées, avec la version de source. Lorsque
la donnée reste inconnue, le signaler explicitement. Les schémas de diffusion
sont distincts de cette réponse interne ; ne pas supposer que le récepteur
transporte déjà chaque champ.

## 4. Archive et version / Archive and version

Pour l'expansion nominative AN, la routine `expand_materialized_votes` exige
un document source non mis en quarantaine, avec statut d'accès actif ou
qualifié et droits non interdits. Ce garde-fou logiciel ne vaut pas autorisation
juridique. Elle lit une copie mémoire bornée (50 Mio compressés au maximum),
compare son SHA-256 à la version documentaire enregistrée, puis inspecte et
parse ces mêmes octets. L'identité de version demeure la référence, pas le
nom du fichier. Aucun nouveau résultat ne doit être associé à une version
qui ne correspond pas. Les observations déjà matérialisées ne sont enrichies
que pour la même version ; les divergences d'annotations ou positions sont
refusées. Une erreur fatale d'import provoque un rollback ; certaines
anomalies de données sont signalées et ignorées.

The pin protects integrity of captured bytes on this expansion path. It does
not prove filesystem authorization, authenticity of remote sources, accuracy
of every member or equivalence of textual versions; nor does it qualify all
other importers. A successful reimport can fill previously empty annotations
for the exact source without overwriting conflicting ones. Back up, verify
the archived original and rights, and test restore and reimport privately
before migrating a working database. Do not repair a mismatch by reassigning
a digest or replacing an existing observation.

## 5. Raccordement et limites / Receiver and limits

Read the [receiver contracts](CONTRAT_SITE_CANDIDAT.md) before integrating a
separate service. Check exact schema revision, canonicalization, event
ordering, receipt, withdrawal and editorial authority. An internal view is
not an export schema. The command below documents the local export options
without exporting or invoking a receiver.

```sh
python manage.py export_outbox --help
```

Before using any actual source or external adapter, qualify its terms, data
rights, network configuration and access. Follow the [security guide](SECURITE.md)
and [licence and data-rights policy](../../THIRD_PARTY.md). No source corpus,
site, payment provider, trained model, publishing authority, production
account or endpoint is supplied by the distribution. No quantified political
accuracy, coverage of a population, production security or universal
compatibility is established here.
