# Titles and abstracts of the apps for the data model pages of the developer wiki.
# The order of this dict is the order of the pages.
APP_DESCRIPTIONS = {
    "wirgarten": (
        "Kern",
        "Der historisch gewachsene Kern von Tapir: Mitglieder, Verträge, Genossenschaftsanteile, "
        "Produkte mit Preisen und Kapazitäten, Anbauperioden, Verteilstationen, Zahlungen mit "
        "SEPA-Mandaten, Warteliste und Fragebögen. Der Code in `tapir/wirgarten` gilt als Legacy, "
        "neue Logik entsteht in den Fach-Apps, die Modelle bleiben aber hier und sind die Basis "
        "fast aller anderen Apps.",
    ),
    "accounts": (
        "Benutzerkonten",
        "Das Benutzerkonto `TapirUser` mit Kontaktdaten und Anmeldung über Keycloak. "
        "`wirgarten.Member` erbt davon und ergänzt die Mitgliedsdaten. Dazu kommen "
        "Änderungsanfragen für die E-Mail-Adresse.",
    ),
    "subscriptions": (
        "Verträge",
        "Ergänzungen zu den Verträgen aus dem Kern: Kündigungsfristen je Produktart und "
        "Anbauperiode sowie die Protokolleinträge für Vertragsänderungen und Widerrufe.",
    ),
    "coop": (
        "Genossenschaft",
        "Protokolleinträge rund um Genossenschaftsanteile (Zeichnung, Kündigung, Widerruf). "
        "Die Anteilsbuchungen selbst liegen in `wirgarten.CoopShareTransaction`.",
    ),
    "deliveries": (
        "Lieferungen",
        "Ausnahmen vom regulären Lieferrhythmus: Joker (Lieferpause eines Mitglieds), "
        "gespendete Lieferungen, verschobene Liefertage und eigene Lieferzyklen.",
    ),
    "pickup_locations": (
        "Verteilstationen",
        "Ergänzungen zu den Verteilstationen aus dem Kern: Kapazitäten in Kistengrößen, "
        "Äquivalenzen zwischen Produktgrößen und Kistengröße sowie Liefergebühren.",
    ),
    "payments": (
        "Zahlungen",
        "Zahlungsrhythmus je Mitglied und Gutschriften. Die eigentlichen Zahlungen und "
        "SEPA-Mandate liegen in `wirgarten.Payment` und `wirgarten.MandateReference`.",
    ),
    "solidarity_contribution": (
        "Solidarbeitrag",
        "Freiwillige Solidarbeiträge der Mitglieder mit Gültigkeitszeitraum, die auf den "
        "Anteilspreis aufgeschlagen oder abgezogen werden.",
    ),
    "waiting_list": (
        "Warteliste",
        "Protokolleinträge für bestätigte Wechsel von der Warteliste. Die Wartelisteneinträge "
        "liegen in `wirgarten.WaitingListEntry`.",
    ),
    "bestell_wizard": (
        "Bestell-Wizard",
        "Darstellungseinstellungen für den öffentlichen Bestell-Wizard, über den sich neue "
        "Mitglieder anmelden.",
    ),
    "associations": (
        "Vereinsmitgliedschaften",
        "Zusätzliche Mitgliedschaften (z. B. in einem Förderverein) mit eigenen Typen und "
        "Preisen je Zeitraum.",
    ),
    "bakery": (
        "Bäckerei",
        "Optionales Modul für Brotanteile: Brote mit Zutaten und Kennzeichnungen, "
        "Kapazitäten je Verteilstation und Liefertag, Brotwünsche der Mitglieder und der "
        "Backplan, der per Solver auf Ofengänge verteilt wird. Abschaltbar per Parameter.",
    ),
    "farming": (
        "Anbau",
        "Optionale Anbau-App: Pflanzenfamilien, Kulturen und Sorten mit Kulturdaten sowie der "
        "Anteilsinhalt, der festlegt, wie viel einer Kultur ein Anteil eines Produkts je "
        "Lieferung enthält. Daraus entsteht der Wochenbedarf. Abschaltbar per Parameter.",
    ),
    "generic_exports": (
        "Exporte",
        "Frei konfigurierbare CSV- und PDF-Exporte und die Ergebnisse ihrer automatischen, "
        "zeitgesteuerten Läufe.",
    ),
    "configuration": (
        "Konfiguration",
        "Alle Einstellungen einer Instanz als typisierte Schlüssel/Wert-Paare. Definiert werden "
        "sie im Code (`parameter_definitions`), gepflegt über die Konfigurationsseite.",
    ),
    "log": (
        "Protokoll",
        "Basis aller Protokolleinträge: wer hat wann was für welches Mitglied geändert. "
        "Die Apps leiten davon eigene Eintragstypen ab.",
    ),
    "utils": (
        "Werkzeuge",
        "Hilfsfunktionen; im Datenmodell nur der Protokolleintrag für importierte Mitglieder.",
    ),
    "core": (
        "Core",
        "Gemeinsame Basis (`TapirModel`, Sidebar, App-Umschalter, Themes); im Datenmodell nur "
        "eine Tabelle für den Health-Check.",
    ),
}
