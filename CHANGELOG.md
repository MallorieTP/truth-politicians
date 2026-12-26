# Changelog and qualification notes / Historique et recette

This is a source-snapshot history, not release certification. Dates,
deployment and broad political accuracy are not inferred from commits.

| Public revision | Scope |
|---|---|
| 1200547075c98b2cfa71a2fac70425ba3fdd4734 | Initial public source snapshot, AGPL-3.0-only. |
| 6e3e61f | Versioned original vote category, delegation and targeted correction annotations; additive migration. |
| edc52ad783b416bbf71a1266ec658b77f8f15121 | Pinned AN archive bytes inspected and parsed from the same capture. |
| bf6c3b90f366d659a6da607fdc32665e5d239d9a | Operator/evidence documentation FR/EN; Windows path correction, engine unchanged from edc52ad. |
| Current documentation candidate | Contributor recipe, verification sheet and Markdown issue/PR templates only. No code, contract, dependency, data, CI or deployment change. |

## Qualification sheet / Fiche de recette

Tested code base: bf6c3b90f366d659a6da607fdc32665e5d239d9a,
Windows/Python 3.12, isolated SQLite runtime, synthetic data, application
network disabled, Python socket-operation audit guard enabled, no receiver.

- Django check: succeeded; migrations on a fresh synthetic database only.
- Existing fixture: 4 synthetic dossiers (official vote, vote comparison,
  two speech-vote); no collection or paid provider.
- SQLite backup and restore with a toy original document: 2 files,
  verified manifest hashes, 80 tables, matching dossier counts,
  source DB hash unchanged, document hash unchanged, nonempty restore
  refused, reconciliation marker retained.
- Existing static review probe: 6 HTML files from internal Django routes,
  no active forms, zero persistent users/reviews added. No live browser
  acceptance or production deployment.
- No new claim of political precision, corpus completeness, live data
  readiness, universal compatibility or security certification.

Run [the exact recipe](outil/docs/CONTRIBUTOR_RECIPES.md) in a new private
runtime. Archive hashes are execution-specific; no runtime, DB, credential
manifest, raw source document, captured HTML or test account is distributed.
The existing source tests and supported platform constraints remain in
[README](README.md), [operator guide](outil/docs/OPERATOR_EVIDENCE.md) and
[security policy](SECURITY.md).
