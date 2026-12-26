# Truth Politicians — outil

Application Django de collecte, normalisation, recherche documentaire, préparation éditoriale et revue. Son interface web est l'espace de travail interne de l'outil. Un site de publication est facultatif et se raccorde séparément.

## Installation locale

Prérequis : Python 3.12. Utiliser une base neuve pour ce premier démarrage. Les commandes suivantes sont exécutées depuis le dossier `outil/`.

### Linux

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip==26.3.1
# Linux x86_64 (employer le verrou aarch64 sur ARM64):
python -m pip install --require-hashes --only-binary=:all: -r requirements-qualification-linux-py312.lock
mkdir -p runtime
python manage.py migrate
python manage.py seed_sources
python manage.py bootstrap_initial_accounts
python manage.py check
python manage.py runserver 127.0.0.1:8000 --insecure --noreload
```

### Windows — PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip==26.3.1
.\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r requirements-qualification-windows-py312.lock
New-Item -ItemType Directory -Force runtime | Out-Null
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_sources
.\.venv\Scripts\python.exe manage.py bootstrap_initial_accounts
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --insecure --noreload
```

Ouvrir `http://127.0.0.1:8000/connexion/`. Le bootstrap crée un administrateur et un éditeur avec identifiants générés, affichés une seule fois dans le terminal. Les conserver dans un gestionnaire de mots de passe ; le premier accès impose leur changement. Relancer le bootstrap sur une installation déjà initialisée est refusé par défaut.

`seed_sources` enregistre les références des sources, sans lancer une collecte ni ajouter un corpus de travail. Le réseau et les envois restent désactivés. Les références et les labels du catalogue ne prouvent pas les droits actuels de collecte/republication : relire [la politique de droits](../THIRD_PARTY.md) et qualifier chaque source avant activation. Le serveur de développement écoute seulement sur cette machine. L'option `--insecure` sert les fichiers statiques locaux avec `DEBUG` désactivé ; ce mode de développement ne doit pas être exposé à Internet.

Un [exemple Docker facultatif](deploy/docker/) est également fourni. Les verrous de qualification sont propres à leur plateforme ; leur présence ne constitue pas un test réalisé sur toutes ces plateformes.

## Configuration

Configurer les variables dans l'environnement du processus ou dans le gestionnaire de services. Le lancement Python ne charge pas automatiquement un fichier `.env`.

| Paramètre | Usage |
|---|---|
| `DV_ENV` | `local` par défaut ; `test`, `private` ou `production` selon l'installation. |
| `DV_RUNTIME_DIR` | Répertoire local de la base, des preuves et des fichiers de travail. |
| `DV_DATABASE_PATH` | Emplacement facultatif de la base SQLite. |
| `DV_SECRET_KEY` | Secret propre à l'installation, obligatoire hors local/test. |
| `DV_ALLOWED_HOSTS` | Hôtes de l'outil autorisés hors local/test. |
| `DV_REVIEW_ATTESTATION_KEY` | Clé privée de revue requise hors local/test. |
| `DV_FINAL_REVIEW_AUTHORITY_INTERNAL_UID` | Réviseur final autorisé ; vide signifie absence d'autorité de revue finale. |
| `DV_NETWORK_MODE` | `disabled` par défaut ; toute activation est un choix explicite de l'administrateur. |

Les installations privées ou de production nécessitent en plus une entrée privée, une configuration HTTPS/proxy cohérente et leurs propres comptes et clés. Voir [SECURITE.md](docs/SECURITE.md). Aucune adresse d'hébergement ou de publication n'est préconfigurée.

Les noms techniques `DV_*`, `dv.*` et `dv_project` restent stables pour préserver les contrats et le schéma des données. Les textes d'interface et la documentation utilisent le nom Truth Politicians.

## Dossiers, revue et export

Le [comparateur](docs/COMPARATEUR_PAROLE_VOTES.md) permet de partir d'une déclaration ou d'une mesure. Les rapprochements restent soumis à leurs preuves, aux versions des textes et aux contrôles éditoriaux. Les comparaisons interprétatives exigent une validation humaine sur leur version exacte.

Les exports sont des données destinées à un récepteur choisi par l'administrateur. La commande `python manage.py export_outbox --help` décrit l'export local de la boîte d'envoi ; elle n'autorise pas la publication. Les [contrats](docs/CONTRAT_SITE_CANDIDAT.md) décrivent la validation, les signatures, les reçus et les conditions de raccordement.

Le connecteur WordPress facultatif exige `DV_WORDPRESS_ENDPOINT`, `DV_WORDPRESS_USERNAME`, `DV_WORDPRESS_APP_PASSWORD` et `DV_WORDPRESS_ALLOWED_HOSTS`. La liste d'hôtes est vide par défaut. L'activation du réseau, l'autorisation d'envoi et la réconciliation du récepteur restent des contrôles distincts ; remplir ces quatre paramètres ne suffit pas à publier.

Un adaptateur d'analyse externe facultatif utilise `DV_ANALYSIS_PROVIDER_ENDPOINT` et `DV_ANALYSIS_PROVIDER_TOKEN`. Aucun fournisseur n'est inclus ou activé. Les propositions retournées restent non validées ; un modèle ne remplace pas les preuves ni la revue humaine.

## Vérification et limites

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
```

Le bilan de qualification privee ne fait pas partie de cette distribution. Les tests autonomes sont documentes dans le README racine.

Les exemples synthétiques sont marqués comme tels. Aucun résultat politique réel, compte de production, fournisseur payant ou droit de publication n'est créé par l'installation.

Pour une base existante, préparer une sauvegarde et vérifier la compatibilité des migrations et des attestations avant changement de version. Les changements de noms de l'adaptateur d'analyse et des métadonnées de capture ne réattestent pas automatiquement d'anciennes propositions ou preuves.

### Versioned nominative vote annotations

The Assemblée nationale importer preserves the source's explicit delegation flag (true, false, or unknown), raw mandate/group references and targeted mise au point or dysfunction entries. A recorded or delegated vote is not proof of physical presence. A null mise au point field is only a fact about that exact source version; it is not proof that no correction exists elsewhere. A targeted entry requires review before a directional comparison; the original recorded category is not overwritten.

Migration 0038 adds an optional JSON annotation to existing observations, default empty/unknown. Review and back up your own database before applying migrations. A qualified reimport of the exact archived source can enrich previously empty annotations; conflicting annotations fail closed. No migration or reimport occurs merely by obtaining this code.

For nominative AN archive expansion, capture a bounded immutable snapshot (50 MiB compressed maximum), check its SHA-256, and inspect and parse the same in-memory ZIP. Replacing the original path after capture cannot change imported observations; malformed archives fail and transactions roll back. This is a scoped provenance guarantee, not a guarantee of filesystem authorization or a redesign of every importer.

## Premier parcours / First workflow

Après la connexion, la base neuve contient le catalogue, pas des observations
qualifiées. Commencer par les tests synthétiques du [guide opérateur FR/EN](docs/OPERATOR_EVIDENCE.md),
puis qualifier les sources et préparer les relations documentaires dans une
installation privée. Ne pas activer un collecteur pour faire apparaître des
résultats de démonstration ; une base vide est un état normal.

English: use a fresh database and the exact platform lock above. Start with
the offline synthetic checks in the operator guide. Source references are not
a document corpus; source rights, corpus coverage, review and delivery must
each be established independently. The Python and Docker recipes are local
evaluation setups, not hardened public hosting instructions.
