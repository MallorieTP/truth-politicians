# Changelog and qualification notes / Historique et recette

This is a source-snapshot history, not release certification. Dates,
deployment and broad political accuracy are not inferred from commits.

| Public revision | Scope |
|---|---|
| 1200547075c98b2cfa71a2fac70425ba3fdd4734 | Initial public source snapshot, AGPL-3.0-only. |
| 6e3e61f | Versioned original vote category, delegation and targeted correction annotations; additive migration. |
| edc52ad783b416bbf71a1266ec658b77f8f15121 | Pinned AN archive bytes inspected and parsed from the same capture. |
| bf6c3b90f366d659a6da607fdc32665e5d239d9a | Operator/evidence documentation FR/EN; Windows path correction, engine unchanged from edc52ad. |
| 0978a27 | Contributor recipe, verification sheet and Markdown issue/PR templates only. No code, contract, dependency, data, CI or deployment change. |

## Qualification sheet / Fiche de recette

The figures below were recorded at `bf6c3b90f366d659a6da607fdc32665e5d239d9a`
on Windows with Python 3.12 and synthetic SQLite data. The original database,
archive and HTML are not distributed. These are historical observations.
A fresh run measures the checked-out revision and may give different counts.

Follow the [PowerShell recipe](outil/docs/CONTRIBUTOR_RECIPES.md) in order
from `outil/`, with its isolated test settings, network guard and empty
runtime. Stop on any error. The commands below refer to that same shell.

1. Check the interpreter with `python --version`. Run `python -B manage.py check`
   and `python -B manage.py migrate --noinput` before creating the fixture.
2. Run the fixture command below. The second command counts dossiers by kind.
   The recorded total was 4 (1 official vote, 1 vote comparison and 2
   speech-vote comparisons).

   ```powershell
   python -B manage.py racc001_http_chain_fixture --manifest (Join-Path $root "fixture-private.json") --run-id SYNTH-DOCS
   python -B manage.py shell -c "from collections import Counter; from atelier.models import EditorialDossier; print(Counter(EditorialDossier.objects.values_list('content_kind', flat=True)))"
   ```

3. Follow the backup section of the recipe, including the toy document,
   `python -B manage.py backup_atelier` and the assignments of `$archive` and
   `$restored`. Read the counts from the restore output. The recorded values
   were `files=2` and `tables=80`. The table count depends on the migrations.

   ```powershell
   python -B manage.py restore_atelier "$archive" --destination "$restored"
   ```

4. Switch to the restored database as below. Run the counting command
   immediately before and after the render. The recorded changes were
   0 persistent users and 0 reviews. The last two commands count HTML
   files (6 recorded) and files with form tags (0 recorded).

   ```powershell
   $env:DV_RUNTIME_DIR = $restored
   $env:DV_DATABASE_PATH = Join-Path $restored "database/atelier.sqlite3"
   $counts = "from django.contrib.auth import get_user_model; from atelier.models import HumanReview; print(get_user_model().objects.count(), HumanReview.objects.count())"
   python -B manage.py shell -c $counts
   python -B manage.py render_review_probe --batch contributor-synthetic
   if ($LASTEXITCODE -ne 0) { throw "Static render failed" }
   python -B manage.py shell -c $counts
   $html = @(Get-ChildItem -LiteralPath (Join-Path $restored "contributor-synthetic") -File -Filter "*.html")
   $html.Count
   @($html | Where-Object { Select-String -LiteralPath $_.FullName -Pattern '<form\b' -Quiet }).Count
   ```

This exercise checks synthetic data and static rendering only. It does not
establish political accuracy, corpus completeness, browser acceptance or
production readiness. Keep the fixture manifest, database and generated
files private. See the [operator guide](outil/docs/OPERATOR_EVIDENCE.md)
and [security policy](SECURITY.md).
