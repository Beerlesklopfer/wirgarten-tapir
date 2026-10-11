# Bildschirmfotos für das Handbuch

Erzeugt die Bilder in `docs/wiki/images/` aus einer **Testinstanz mit Beispieldaten**
(eigene Datenbank, Keycloak gemockt, Rechte = Superuser). Niemals gegen eine Instanz mit echten
Mitgliederdaten laufen lassen – das Wiki ist öffentlich.

```sh
podman exec tapir-test-db psql -U tapir -d tapir -c "CREATE DATABASE tapir_shots"
M="venv/bin/python docs/wiki/tools/screenshots/shots_manage.py"
$M migrate && $M parameter_definitions && $M populate --reset_all --org=wirgarten
$M shell < docs/wiki/tools/screenshots/setup_shots.py   # gibt Session-IDs und Mitglieds-ID aus
$M collectstatic --noinput && $M runserver 127.0.0.1:8100 --noreload &
podman run --rm --network host -v $PWD/docs/wiki/tools/screenshots/take.py:/take.py:ro,Z \
  -v $PWD/docs/wiki/images:/out:Z mcr.microsoft.com/playwright/python:v1.49.1-noble \
  bash -c "pip install -q playwright==1.49.1; python /take.py <ADMIN_SESSION> <MEMBER_SESSION> <MEMBER_ID>"
```
