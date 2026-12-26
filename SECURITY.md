# Security policy

Report suspected vulnerabilities privately through the repository's private vulnerability reporting feature (GitHub Security / Advisories, when enabled) to the repository maintainer. If private reporting is unavailable, contact the maintainer using a private channel they have explicitly provided; do not publish vulnerability details to a public issue. Maintainers should enable private vulnerability reporting on the new repository before public release. No personal email address is published or implied here. Include affected version/commit, the relevant area, impact, and technical reproduction using synthetic inputs only. Never include secrets, other people's personal data, production data or live credentials.

The supported deployment for this source snapshot is local/private, not a public-facing editorial site. The initial local service is loopback-only, collection and sending are disabled. Keep the environment-specific secrets outside Git; do not expose the development server. Before hosting, establish HTTPS, trusted reverse proxy and network ACLs, isolated runtime, least-privilege accounts, backup restore tests, and an independent deployment review. Source findings cannot establish server configuration security. Check third-party requirements regularly and renew SHA-256 pins when security patches are released.

See [operator security guide](outil/docs/SECURITE.md), [licence and data-rights policy](THIRD_PARTY.md), and [setup](outil/README.md).

For a fresh local evaluation, follow the [operator guide](outil/docs/OPERATOR_EVIDENCE.md).
The application setting that disables collection is not equivalent to a
container-level or host-level network isolation policy. The archive pin
documents integrity after capture, not publisher identity, source permission
or all filesystem access controls. Verify the supported branch and actual
deployment before making a security claim. Reporting instructions do not
imply that a particular private reporting channel has already been enabled.

The [disposable contributor recipe](outil/docs/CONTRIBUTOR_RECIPES.md) demonstrates SQLite restore and static review only in an isolated synthetic runtime. Treat its fixture credential manifest and backup as private. Never place vulnerability details in the public bug/feature templates.
