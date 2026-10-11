# Paketierung und Betrieb

> **Abstract:** Neben dem Docker-Image gibt es ein selbstständiges Debian-Paket (trixie, amd64):
> Es bringt unter `/opt/tapir` ein eigenes Python 3.14, ein venv mit gehashten Abhängigkeiten,
> den App-Code, das gebaute Frontend und mjml mit. `apt install` fragt per debconf nach URL,
> Datenbank, Redis und Keycloak, legt `/etc/tapir/tapir.env` an, migriert und startet drei
> systemd-Dienste. Ein GitHub-Workflow baut das Paket bei Tags und veröffentlicht ein signiertes
> APT-Repository auf GitHub Pages.

## Bau und Veröffentlichung

```mermaid
flowchart LR
    Tag[Tag v* oder manuell] --> B1[pnpm build → dist/]
    B1 --> B2[packaging/build-deb.sh<br>Container debian:trixie]
    B2 --> B3[dpkg-buildpackage<br>debian/rules → build-venv.sh]
    B3 --> DEB[tapir_*.deb]
    DEB --> REL[GitHub Release deb-&lt;version&gt;]
    REL --> REPO[build-apt-repo.sh<br>letzte 3 Versionen,<br>apt-ftparchive, GPG-Signatur]
    REPO --> GP[GitHub Pages<br>trixie main]
```

Lokal: `pnpm install && pnpm run build`, dann `packaging/build-deb.sh [version]`; das Paket
liegt in `build-deb/`.

## Inhalt des Pakets

```mermaid
flowchart TB
    subgraph opt["/opt/tapir"]
        py["python/ – CPython 3.14 via uv"]
        venv["venv/ – poetry export --extras bakery, --require-hashes"]
        app["app/ – manage.py, tapir/, dist/, collectstatic, compilemessages"]
        mjml["mjml/"]
        ver["version.env – TAPIR_VERSION"]
    end
    app -->|Symlinks| var["/var/lib/tapir<br>media, filepond_*, emails_from_celery"]
    app -->|".env.local →"| etc["/etc/tapir/tapir.env"]
    bin["/usr/bin/tapir-manage"] --> app
```

## Installation (postinst)

```mermaid
sequenceDiagram
    participant A as apt
    participant DC as debconf
    participant P as postinst
    participant PG as PostgreSQL
    participant SD as systemd
    A->>DC: site_url, database_auto, database_url, redis_url,<br>keycloak_*, gunicorn_bind
    A->>P: configure
    P->>P: Systembenutzer tapir, /var/lib/tapir, /var/log/tapir
    P->>P: Erstinstallation: tapir.env mit zufälligem SECRET_KEY
    P->>P: debconf-Antworten in tapir.env, Keycloak-Secret aus debconf löschen
    opt database_auto
        P->>PG: Rolle + DB tapir mit Zufallspasswort (nur wenn nicht vorhanden)
    end
    P->>P: tapir-manage migrate + parameter_definitions<br>(Upgrade nur mit TAPIR_MIGRATE_ON_UPGRADE=true)
    P->>SD: Upgrade: try-restart tapir.target
```

## Dienste

| Unit | Startet |
|---|---|
| `tapir.target` | Fasst die drei Dienste zusammen |
| `tapir-web` | `gunicorn tapir.wsgi:application --bind ${GUNICORN_BIND} --workers ${GUNICORN_WORKERS}` |
| `tapir-celery` | `celery -A tapir worker` |
| `tapir-celery-beat` | `celery -A tapir beat`, Zeitplan in `/var/lib/tapir/celerybeat-schedule` |

Alle laufen als Benutzer `tapir`, lesen `/opt/tapir/version.env` und `/etc/tapir/tapir.env`
und sind gehärtet (`ProtectSystem=strict`, schreibbar nur `/var/lib/tapir`, `/var/log/tapir`).
Davor gehört ein Reverse-Proxy (nginx oder caddy).

`tapir-manage <befehl>` ruft `manage.py` mit der Paketumgebung auf und wechselt als root
automatisch zum Benutzer `tapir`.

## APT-Repository einbinden

```sh
curl -fsSL https://<owner>.github.io/<repo>/tapir-archive-keyring.gpg \
  | sudo tee /usr/share/keyrings/tapir-archive-keyring.gpg >/dev/null
echo "deb [signed-by=/usr/share/keyrings/tapir-archive-keyring.gpg] https://<owner>.github.io/<repo> trixie main" \
  | sudo tee /etc/apt/sources.list.d/tapir.list
sudo apt update && sudo apt install tapir
```

Der Signierschlüssel liegt nur als Secret `APT_GPG_PRIVATE_KEY` im Repository.

## Deinstallation

`apt purge tapir` entfernt `/etc/tapir` und `/var/log/tapir`, behält aber `/var/lib/tapir`
und die Datenbank.

## Docker-Image

`docker-build.yml` (manuell) baut das Frontend und schiebt ein Image nach
`ghcr.io/<repo>`.
