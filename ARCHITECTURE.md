# Architecture

This application is a Django workspace for the engine, not a public editorial website. Its boundaries are:

1. `outil/atelier/services/collector.py`, `feeds/`, `speech/`: bounded retrieval and normalization of configured public sources; network off unless explicitly enabled. Source documents are untrusted.
2. `outil/atelier/models.py`, migrations, provenance and evidence vault: versioned facts, source references and private evidence. SQLite is the local default, MariaDB is optional and its operational tests are separate.
3. Documentary research, thematic comparison and verification services: propose matches between source passages, votes and political actors. Human review, source qualification and inability to conclude are separate outcomes.
4. Internal Django account/role controls, templates, review and verification views: no automatic public site, no production accounts or corpus included.
5. `outil/contracts/`, `outil/reference/`, `atelier/services/publication.py` and outbox: versioned payloads, eligibility, signature/receipt and optional receiver contracts. A successful export or receipt is not a public publication authorization.

Use the source-only checkout to run synthetic fixtures. Configuration and data belong to a separate private runtime. The engine is not an authoritative automatic truth detector; it must retain source provenance, date, scope, limitations, and human decisions. Endpoints, credentials, model provider, source rights and output destination are deployment choices. See the [security guide](outil/docs/SECURITE.md) and [contract docs](outil/docs/CONTRAT_SITE_CANDIDAT.md).
