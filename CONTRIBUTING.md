# Contributing / Contribuer

Contributions are welcome via a clearly scoped issue or pull request. First explain the problem and expected result, limit changes to the engine, keep the interfaces and compatibility contracts stable unless the change is agreed, add a reproducible synthetic regression test, and run the checks in the README. Do not upload production data, credentials, private paths, third-party documents, or raw political claims. Link the primary-source references instead.

Submit only code you have rights to contribute under AGPL-3.0-only, and individually identify any reused third-party material, version, original source, licence, notice and compatibility. Do not add code, assets or datasets of unknown provenance. Preserve all upstream notices and report licence changes with the lockfile. No contributor agreement or reassignment of copyright is implied.

Use a new branch. Review before merging. Changes to source permissions, data ingestion, publication gates, account boundaries or external transmission need particular scrutiny. Do not directly publish political conclusions as a test.

See [SECURITY.md](SECURITY.md) for private vulnerability reports. Public issue reports should never include exploit payloads or sensitive details.

For data or parser changes, test the exact source version and retain original
recorded values separately from subsequent annotations. Include negative or
unknown cases, not only happy paths. See the [operator/evidence guide](outil/docs/OPERATOR_EVIDENCE.md)
for offline synthetic tests. A documentation-only change should also check
relative links, command names/options and license/source boundary statements;
do not silently alter contracts, payloads, dependencies or migrations.

Use the [contributor recipes](outil/docs/CONTRIBUTOR_RECIPES.md) and the [qualification sheet](CHANGELOG.md) for a disposable database, synthetic static render and backup/restore. Issue and pull request templates are available under [.github](.github/). Never attach the fixture credential manifest or backup. Private vulnerability reporting continues via [SECURITY.md](SECURITY.md); these templates do not enable or change repository security settings.
