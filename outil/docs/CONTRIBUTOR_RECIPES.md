# Recette contributeur / Contributor recipes

## Suite complète hors réseau / Full offline suite

Depuis `outil/`, utiliser une console PowerShell dédiée et Python 3.12
avec les dépendances de `requirements-qualification-windows-py312.lock`.
Le répertoire temporaire est unique et la base SQLite reste en mémoire.

```powershell
Get-ChildItem Env:DV_* | ForEach-Object { Remove-Item -LiteralPath "Env:$($_.Name)" }
$root = Join-Path $PWD ("runtime/suite-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $root -ErrorAction Stop | Out-Null
$env:TEMP = $env:TMP = $env:DV_RUNTIME_DIR = $root
$env:DV_ENV = "test"
$env:DV_NETWORK_MODE = "disabled"
$env:DV_AUDIT_ALLOW_LOOPBACK = "0"
$env:DV_DATABASE_PATH = ":memory:"
$env:PYTHONPATH = (Resolve-Path scripts/offline_guard).Path
python -B manage.py test atelier
if ($LASTEXITCODE -ne 0) { throw "Échec de la suite complète" }
python -B ci_public.py
if ($LASTEXITCODE -ne 0) { throw "Échec de la CI publique" }
```

Sous Windows sans droit de créer des liens symboliques, le résultat attendu
est de **1 323 tests, 0 échec, 0 erreur et 67 ignorés**. Utiliser
`python -B manage.py test atelier -v 2` pour voir chaque motif. La CI
publique exige séparément 11 groupes complets (117 tests à cette révision),
sans aucun test ignoré. Après vérification, conserver les résultats utiles
et retirer uniquement le répertoire temporaire créé pour cette exécution.

| Tests ignorés | Motif |
| ---: | --- |
| 24 | Contrat PHP historique désactivé (`DV_RACC001_PHP_CONTRACT`), six tests dans quatre classes |
| 26 | Intégration WordPress locale désactivée (`DV_RACC001_LIVE_WORDPRESS`), dont les tests hérités |
| 1 | Script PHP canonique absent (`site_canonical_test_missing`, chemin réservé `fixtures/optional-external-resources/not-provided-1`) |
| 2 | Création de liens symboliques indisponible sur l’hôte. Si elle est autorisée, attendre 65 ignorés au total |
| 13 | Compatibilité avec les échantillons officiels BUILD-002 R2, dont deux contrôles du même fichier ODSEN |
| 1 | État de publication de l’original LIOT dans A46. Le refus du synthétique en production reste testé séparément |

Les pièces non distribuées utilisées par ces 14 derniers contrôles sont
`fixtures/DV_CAS_AN16_3289_LIOT.original.json` et, sous
`atelier/fixtures/build002/official_samples/`, les fichiers suivants.

- Assemblée nationale — `an_votes_official_one.json`, `an_votes_official_one.json.zip`,
  `an_amo_official_one.json.zip`, `an_amendements_official_one.json`,
  `an_questions_official_one.json`, `an_dossiers_official_one.json`,
  `an_syceron_official_fragment.xml`.
- Sénat — `senat_odsen_official_two.json`, `senat_scrutin_detail_official.html`,
  `senat_akn_depots_head.xml`, `senat_dosleg_index_official.html`.
- Élysée — `elysee_index_official.html`.

Chaque contrôle s’exécute dès que sa pièce est présente. Seule son absence
déclenche le motif `pièce non distribuée dans le dépôt public : <nom>`.
Les six séparations de contrôles R2 et celle d’A46 ajoutent sept tests.

Les tests de comportement utilisent des données fictives créées à la volée.
Ils ne nécessitent plus les fichiers suivants sous `atelier/fixtures/build002/`.

- R1 — `an_amo10_xvii.json`, `an_votes_xvii.json`, `an_comptes_rendus_xvii.json`
  et `senat_comptes_rendus.json`.
- R3 — `r3/actors_260.json.zip` et `r3/syceron_7_members.xml.zip`.
- R3 et R4 — `official_samples/details/elysee_index_mini.html`,
  `official_samples/details/URL_MAP.json` et `official_samples/details/elysee_detail_transparence.html`.

R2 teste aussi un scrutin en ZIP et la réingestion ODSEN sur des exemples
inventés. R2, R3 et R5 partagent un extrait XML Syceron fictif pour les
contrôles de déclaration, de qualification et de rattachement à la preuve.

## Décomptes partiels et rubriques du Sénat / Partial counts and Senate headings

Depuis `outil/`, lancer `python -m unittest atelier.tests.test_vote_consistency`
sur les exemples fictifs, sans base ni collecte. Pour un scrutin public,
les pour et contre connus ne peuvent dépasser les exprimés. Leur somme doit
les égaler si les trois chiffres sont connus. Les exprimés et abstentions
connus bornent les votants, eux-mêmes limités par les inscrits. Ces bornes
se propagent même si un total manque, sans renseigner les valeurs absentes.
Les contenus de `template`, `script` et `style` sont ignorés pour la liste nominale.
Un nouveau titre HTML interrompt la rubrique nominale. Seul un libellé
reconnu en h2, h3 ou h4 permet de reprendre les attributions.

## Démonstration locale, sans collecte / Offline synthetic demo

Le dépôt fournit une fixture synthétique et une commande de rendu HTML
statique, pas une base politique de démonstration ni un site de publication.
Le parcours ci-dessous crée quatre dossiers fictifs (un fait de vote,
une comparaison vote-vote, deux comparaisons parole-vote personnelles et
collectives), sauvegarde une base SQLite jetable, restaure dans une zone
distincte, puis rend six vues hors réseau. Aucun fournisseur, compte réel,
collecteur, export ou récepteur n'est nécessaire.

**Préparation.** Voir [installation](../README.md) et
[guide opérateur](OPERATOR_EVIDENCE.md) pour Python 3.12 et le verrou de
dépendances. Utiliser uniquement une copie neuve des sources et une
nouvelle console de test. Ne pas exécuter dans une installation active.
Les commandes ci-dessous supposent l'environnement Python déjà activé et
le répertoire de travail `outil/`. Le bloc PowerShell a été vérifié sur
Windows ; une adaptation Linux reste à vérifier sur cette plateforme.

Ouvrir une nouvelle console PowerShell dédiée. Retirer les variables DV
héritées de **cette console seulement**, créer un runtime unique, désactiver
l'accès réseau applicatif et les opérations socket contrôlées par la garde
Python. Cette garde n'est pas une isolation réseau de l'OS ; ne pas
l'interpréter comme un durcissement de production.

```powershell
Get-ChildItem Env:DV_* | ForEach-Object { Remove-Item -LiteralPath "Env:$($_.Name)" }
$root = Join-Path ([System.IO.Path]::GetTempPath()) ("truth-synth-" + [guid]::NewGuid().ToString("N"))
$env:DV_ENV = "test"
$env:DV_NETWORK_MODE = "disabled"
$env:DV_RUNTIME_DIR = $root
$env:DV_DATABASE_PATH = Join-Path $root "atelier.sqlite3"
$env:PYTHONPATH = (Resolve-Path scripts/offline_guard).Path
$env:DV_AUDIT_ALLOW_LOOPBACK = "0"
New-Item -ItemType Directory -Path $root -ErrorAction Stop | Out-Null
python -B manage.py check
if ($LASTEXITCODE -ne 0) { throw "Command failed" }
python -B manage.py migrate --noinput
if ($LASTEXITCODE -ne 0) { throw "Command failed" }
python -B manage.py racc001_http_chain_fixture --manifest (Join-Path $root "fixture-private.json") --run-id SYNTH-DOCS
if ($LASTEXITCODE -ne 0) { throw "Command failed" }
```

Arrêter immédiatement si une commande échoue. La fixture écrit un
manifeste avec des identifiants **fictifs mais utilisables dans cette
base isolée** : ne pas l'afficher, copier, versionner ou partager.
Le runtime, la sauvegarde et la restitution demeurent privés. Aucun
raccord WordPress n'est invoqué bien que la commande de fixture contienne
ce nom dans son historique.

## Sauvegarde/restauration SQLite jetable / Disposable backup and restore

Le petit fichier suivant est volontairement fictif. Il sert à vérifier
que la commande sauvegarde aussi les originaux dans le volume runtime ;
ce n'est ni un document politique ni une preuve qualifiée.

```powershell
New-Item -ItemType Directory -Path (Join-Path $root "raw-snapshots") -Force -ErrorAction Stop | Out-Null
[IO.File]::WriteAllText((Join-Path $root "raw-snapshots/SYNTHETIC-EVIDENCE.txt"), "Synthetic document test only.", [Text.UTF8Encoding]::new($false))
$before = (Get-FileHash -LiteralPath $env:DV_DATABASE_PATH -Algorithm SHA256).Hash
python -B manage.py backup_atelier
if ($LASTEXITCODE -ne 0) { throw "Command failed" }
$archives = @(Get-ChildItem -LiteralPath (Join-Path $root "backups") -Filter "*.zip")
if ($archives.Count -ne 1) { throw "Expected one new backup" }
$archive = $archives[0].FullName
$restored = Join-Path $root "restored"
python -B manage.py restore_atelier "$archive" --destination "$restored"
if ($LASTEXITCODE -ne 0) { throw "Restore failed" }
if ((Get-FileHash -LiteralPath $env:DV_DATABASE_PATH -Algorithm SHA256).Hash -ne $before) { throw "Original database changed" }
Get-Content -LiteralPath (Join-Path $restored ".dv-restored-unreconciled")
```

Attendre `status=restored_and_verified` et
`active_database_untouched=true`. La recette a observé deux membres,
80 tables, quatre dossiers synthétiques, zéro revue, un compte de test,
le document fictif restauré octet pour octet et le fichier de base source
inchangé. Les hachages de l'archive et des membres sont spécifiques à
chaque exécution. Le marqueur doit contenir
`receiver_reconciliation_required`.

Un deuxième appel vers la même destination non vide est refusé avec
`restore_destination_not_empty`. Ne pas le contourner, ne pas effacer
un répertoire réel et ne pas remplacer une base active. Si l'essai échoue,
conserver le diagnostic dans l'espace privé et repartir d'un runtime neuf.
Les sauvegardes réelles portent la classification `private_sensitive` :
le ZIP n'est pas présenté comme chiffré. La recette ne teste ni une
restauration MariaDB ni une reprise après panne avec un récepteur réel.
Les originaux restaurés restent sous `documents/` dans la zone de
restauration ; cet exercice ne remet pas en service un coffre ou un
planificateur. Voir [sécurité](SECURITE.md).

## Voir les six vues / Inspect six static views

Utiliser la **copie restaurée**, pas le runtime initial. La commande
existante `render_review_probe` vérifie le mode test hors réseau et le
marqueur de restauration. Elle ouvre les routes avec le client Django
interne, neutralise les formulaires et revient en arrière sur le compte
temporaire ; elle ne crée pas de revue persistante.

```powershell
$env:DV_RUNTIME_DIR = $restored
$env:DV_DATABASE_PATH = Join-Path $restored "database/atelier.sqlite3"
python -B manage.py render_review_probe --batch contributor-synthetic
if ($LASTEXITCODE -ne 0) { throw "Static render failed" }
Get-ChildItem -LiteralPath (Join-Path $restored "contributor-synthetic") -Filter "*.html"
```

Dans un navigateur local hors ligne, ouvrir directement les fichiers
`login.html`, `dashboard.html`, `dossiers.html`,
`official_vote.html`, `vote_comparison.html` et `speech_vote.html`.
Aucune session de serveur ou connexion à un site externe n'est requise.
Les liens sont illustratifs : **ne pas les suivre**. Les pages sont
statiques, non interactives ; des liens et passages fictifs ne sont pas
des citations réelles. La capture choisit le premier dossier de chaque
type ; les deux dossiers parole-vote existent en base mais ce rendu ne
prouve pas que deux pages parole-vote distinctes ont été inspectées.

La vérification au parent logiciel indiqué dans la
[fiche de recette](../../CHANGELOG.md) a produit ces six HTML via les
routes Django internes et confirmé l'absence de formulaires actifs et
de script externe dans leur rendu. Aucun test de navigateur interactif,
déploiement, publication, collecte ni exactitude politique indépendante.
À la fin, fermer la console dédiée et supprimer manuellement ce runtime
unique de test lorsque ses preuves expurgées ne sont plus utiles.
Ne joindre que les résultats synthétiques expurgés aux issues.

English summary: create a fresh, isolated test runtime, use the existing
synthetic fixture, SQLite backup and empty-directory restore commands,
then render the six static pages only on the restored copy. Do not start
a collector, follow illustrative URLs, disclose the fixture credential
manifest, or attach the archive. A successful static render is not a
live UI acceptance test, publisher authorization, or empirical accuracy
measurement. The commands require adaptation and verification outside
the tested Windows/Python 3.12 environment.

## Contrôle des PR vers main / Public PR checks

Le contrôle `truth-public-python` vérifie le dernier commit proposé. Il exige
les huit tests de cohérence des votes et les dix autres groupes déclarés
dans `outil/ci_public.py`. Il contrôle Django, les migrations manquantes,
les décomptes, les listes nominatives, la provenance, le catalogue, les
justificatifs et la configuration publique. Tout groupe manquant ou sous
son minimum, test ignoré, échec attendu ou résultat incomplet bloque le
contrôle. Les minima évoluent avec les tests, sous revue indépendante.

Pour reproduire la recette sous Linux x86-64, partir de `outil/` dans un
environnement Python 3.12 isolé et neuf, sans données ni accès de service.
Dans un shell Bash dédié, exécuter les commandes suivantes.

```bash
set -euo pipefail
python -I -m pip --disable-pip-version-check install --no-cache-dir --require-hashes --only-binary=:all: -r requirements-qualification-linux-py312.lock
python -I -m pip check
export DV_ENV=test DV_NETWORK_MODE=disabled DV_AUDIT_ALLOW_LOOPBACK=0
export DV_DATABASE_PATH=:memory: PYTHONPATH="$PWD/scripts/offline_guard"
export DV_RUNTIME_DIR="$(mktemp -d)"
python -B ci_public.py
rmdir "$DV_RUNTIME_DIR"
```

Le téléchargement des dépendances nécessite le réseau. La garde Python du
projet s’applique aux tests. Elle ne constitue pas un isolement système.
En cas d’interruption, vérifier le seul dossier temporaire créé avant de
retirer les résidus de cette recette. Aucun déploiement, accès à un corpus
privé ou envoi de justificatifs ne fait partie de ce contrôle.
