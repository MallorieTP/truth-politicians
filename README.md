# Truth Politicians

**FR.** Outil ouvert de collecte, normalisation et comparaison documentee de prises de parole publiques et de votes. Les preuves, les versions et les differences entre faits verifies, interpretation et incertitude sont conservees pour la revue humaine. Le moteur ne constitue ni un arbitre automatique de la verite ni un site de publication.

**EN.** Open-source toolkit for collection, normalization, evidence-backed comparison of public statements and votes, and human editorial review. The engine is not an automatic truth arbiter or a publishing website. Each deployment supplies its own sources, data and editorial process.

- Code / source: [`outil/`](outil/)
- Installation and configuration: [`outil/README.md`](outil/README.md)
- Publication boundary: [`outil/PUBLIC_EXPORT.md`](outil/PUBLIC_EXPORT.md)
- Security: [`outil/docs/SECURITE.md`](outil/docs/SECURITE.md)
- Contracts: [`outil/docs/CONTRAT_SITE_CANDIDAT.md`](outil/docs/CONTRAT_SITE_CANDIDAT.md)
- License: [AGPL-3.0-only](LICENSE); [notice](NOTICE.md), [dependency and data rights](THIRD_PARTY.md), [dependency inventory](THIRD_PARTY_INVENTORY.json).
- [Architecture](ARCHITECTURE.md), [contribute](CONTRIBUTING.md), [security reporting](SECURITY.md).

## Local verification / verification locale

Python 3.12; install the pinned dependencies for your platform, preferably the hash-locked qualification file. Use a fresh local environment; never point the tool at an existing production database. The default local network mode is disabled. See the installation guide for exact commands. With dependencies installed, from `outil/`:

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python -m unittest discover -s tests -p 'test_*.py'
python manage.py test atelier.tests.test_public_tool_configuration atelier.tests.test_evidence_vault atelier.tests.test_public_xml_safety
```

The synthetic JSON fixtures are not real political findings. Some parser tests deliberately refer to public-figure names and use fictitious documents mocked in memory; no statement in a test should be read as a real quotation. External receiver integration recipes may require optional external test files not distributed here. Private workstation paths have been removed from the candidate defaults; explicit environment configuration can supply independent receiver fixtures. No production data, credentials, private deployment configuration, or site is distributed.

The public source release is a new snapshot without private version history. No claim is made about broad adoption, production readiness, or accuracy. Contributions, issue reports and evidence-based improvements are welcome. Never submit personal data, unredacted credentials, or non-redistributable source documents.

## Start here / Pour commencer

| Goal / Besoin | Documentation |
|---|---|
| Run the engine locally / Démarrer l'outil local | [Python setup](outil/README.md) or [Docker example](outil/deploy/docker/README.md) |
| Understand and verify one comparison / Comprendre un rapprochement | [Operator and evidence guide (FR/EN)](outil/docs/OPERATOR_EVIDENCE.md) |
| View a synthetic local demo and test restore / Essayer sans collecte et tester la restauration | [Contributor recipes (FR/EN)](outil/docs/CONTRIBUTOR_RECIPES.md) |
| See version history and tested limits / Versions et limites de recette | [Changelog and qualification sheet](CHANGELOG.md) |
| Build a separate receiver / Raccorder un site indépendant | [Versioned receiver contracts](outil/docs/CONTRAT_SITE_CANDIDAT.md) |
| Check source rights and software licences / Vérifier les droits | [Third-party policy](THIRD_PARTY.md) and [NOTICE](NOTICE.md) |

A successful import, a supported schema, an exact checksum and a passing test
are different things. None establishes a political conclusion, complete corpus,
publisher permission or a production-ready deployment. Use the same evidence
and review standard for every actor.
