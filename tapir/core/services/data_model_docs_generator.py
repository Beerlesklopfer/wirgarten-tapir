import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from django.apps import apps
from django.db import models
from django.db.models.fields import NOT_PROVIDED

from tapir.log.models import LogEntry

PAGE_PREFIX = "Development-Datenmodell"
GENERATED_NOTICE = (
    "<!-- Generiert mit `python manage.py generate_datamodel_docs`. "
    "Nicht von Hand bearbeiten, Beschreibungen stehen in "
    "tapir/core/services/data_model_docs_descriptions.py -->"
)
AUTO_DOCSTRING = re.compile(r"^\w+\(.*\)$", re.DOTALL)
TIMESTAMP_FIELDS = {"created_at", "updated_at"}
MAX_MODELS_WITH_ALL_ATTRIBUTES = 12
UMLAUTS = str.maketrans(
    {
        "ä": "ae",
        "ö": "oe",
        "ü": "ue",
        "Ä": "Ae",
        "Ö": "Oe",
        "Ü": "Ue",
        "ß": "ss",
        " ": "-",
    }
)


def page_name_for(title: str) -> str:
    return f"{PAGE_PREFIX}-{title.translate(UMLAUTS)}"


@dataclass
class AppDocumentation:
    label: str
    title: str
    abstract: str
    models: list = field(default_factory=list)
    log_entries: list = field(default_factory=list)

    @property
    def page_name(self):
        return page_name_for(self.title)


class DataModelDocsGenerator:
    """Writes the data model pages of the developer wiki from the Django model meta data."""

    @classmethod
    def generate(cls, output_dir: Path, descriptions: dict) -> list[Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        app_docs = cls.collect_apps(descriptions)
        app_titles = {app_doc.label: app_doc.title for app_doc in app_docs}
        written = []
        for app_doc in app_docs:
            path = output_dir / f"{app_doc.page_name}.md"
            path.write_text(cls.render_app_page(app_doc, app_titles), encoding="utf-8")
            written.append(path)
        overview = output_dir / f"{PAGE_PREFIX}.md"
        overview.write_text(cls.render_overview(app_docs), encoding="utf-8")
        written.append(overview)
        return written

    @classmethod
    def collect_apps(cls, descriptions: dict) -> list[AppDocumentation]:
        by_label = {}
        for model in apps.get_models():
            if not model.__module__.startswith("tapir."):
                continue
            label = model._meta.app_label
            if label not in by_label:
                title, abstract = descriptions.get(label, (label.title(), ""))
                by_label[label] = AppDocumentation(
                    label=label, title=title, abstract=abstract
                )
            if cls.is_log_entry(model):
                by_label[label].log_entries.append(model)
            else:
                by_label[label].models.append(model)

        order = list(descriptions.keys())
        return sorted(
            by_label.values(),
            key=lambda doc: (
                order.index(doc.label) if doc.label in order else len(order),
                doc.label,
            ),
        )

    @staticmethod
    def is_log_entry(model) -> bool:
        return issubclass(model, LogEntry) and model is not LogEntry

    @staticmethod
    def own_fields(model) -> list:
        parent_fields = set()
        for parent in model._meta.parents:
            parent_fields.update(f.name for f in parent._meta.concrete_fields)
        result = []
        for model_field in model._meta.get_fields():
            if model_field.auto_created and not model_field.concrete:
                continue
            if not (model_field.concrete or model_field.many_to_many):
                continue
            if model_field.name in parent_fields:
                continue
            if getattr(model_field.remote_field, "parent_link", False):
                continue
            result.append(model_field)
        return result

    @staticmethod
    def entity_name(model, home_label: str) -> str:
        if model._meta.app_label == home_label:
            return model.__name__
        return f"{model._meta.app_label}_{model.__name__}"

    @classmethod
    def page_link(cls, model, app_titles: dict) -> str:
        title = app_titles.get(model._meta.app_label)
        if title is None:
            return f"`{model._meta.label}`"
        return f"[{model._meta.label}]({page_name_for(title)}#{model.__name__.lower()})"

    @staticmethod
    def field_type(model_field) -> str:
        name = type(model_field).__name__
        if isinstance(model_field, models.CharField) and model_field.max_length:
            return f"{name}({model_field.max_length})"
        if isinstance(model_field, models.DecimalField):
            return f"{name}({model_field.max_digits},{model_field.decimal_places})"
        return name

    @staticmethod
    def field_key(model_field) -> str:
        if model_field.primary_key:
            return "PK"
        if model_field.is_relation and not model_field.many_to_many:
            return "FK"
        if model_field.unique:
            return "UK"
        return ""

    @staticmethod
    def default_text(model_field) -> str:
        if getattr(model_field, "auto_now", False):
            return "jetzt (bei jedem Speichern)"
        if getattr(model_field, "auto_now_add", False):
            return "jetzt (beim Anlegen)"
        default = model_field.default
        if default is NOT_PROVIDED:
            return ""
        if callable(default):
            inner = getattr(default, "func", default)
            return f"`{getattr(inner, '__name__', repr(inner))}()`"
        return f"`{default!r}`"

    @staticmethod
    def escape(text) -> str:
        return str(text).replace("|", "\\|").replace("\n", " ").strip()

    @classmethod
    def description_text(cls, model_field) -> str:
        parts = []
        verbose = str(getattr(model_field, "verbose_name", "") or "")
        if verbose and verbose.replace(" ", "_") != model_field.name:
            parts.append(verbose)
        help_text = str(getattr(model_field, "help_text", "") or "")
        if help_text:
            parts.append(f"<br>_{help_text}_")
        if model_field.choices:
            choices = ", ".join(
                f"`{value}` = {label}" for value, label in model_field.flatchoices
            )
            parts.append(f"<br>Werte: {choices}")
        return cls.escape(" ".join(parts))

    @classmethod
    def relation_text(cls, model_field, app_titles: dict) -> str:
        if not model_field.is_relation:
            return ""
        target = cls.page_link(model_field.related_model, app_titles)
        if model_field.many_to_many:
            through = model_field.remote_field.through
            if through._meta.auto_created:
                return f"n:m → {target}"
            return f"n:m → {target} über `{through.__name__}`"
        kind = "1:1 →" if model_field.one_to_one else "n:1 →"
        on_delete = model_field.remote_field.on_delete.__name__
        related_name = model_field.remote_field.related_name
        reverse = f", rückwärts `{related_name}`" if related_name else ""
        return f"{kind} {target} ({on_delete}{reverse})"

    @classmethod
    def mermaid_relation(cls, model_field, home_label: str) -> str:
        source = cls.entity_name(model_field.model, home_label)
        target = cls.entity_name(model_field.related_model, home_label)
        if model_field.many_to_many:
            arrow = "}o--o{"
        elif model_field.one_to_one:
            arrow = "|o--o|" if model_field.null else "||--o|"
        else:
            arrow = "|o--o{" if model_field.null else "||--o{"
        return f'    {target} {arrow} {source} : "{model_field.name}"'

    @classmethod
    def mermaid_attribute(cls, model_field) -> str:
        type_name = type(model_field).__name__
        key = cls.field_key(model_field)
        key_text = f" {key}" if key else ""
        return f"        {type_name} {model_field.name}{key_text}"

    @classmethod
    def render_er_diagram(cls, app_doc: AppDocumentation, models_to_draw) -> str:
        lines = ["```mermaid", "erDiagram"]
        keys_only = len(models_to_draw) > MAX_MODELS_WITH_ALL_ATTRIBUTES
        relations = []
        external = set()
        for model in models_to_draw:
            name = cls.entity_name(model, app_doc.label)
            lines.append(f"    {name} {{")
            for model_field in cls.own_fields(model):
                if model_field.many_to_many or model_field.name in TIMESTAMP_FIELDS:
                    continue
                if keys_only and not cls.field_key(model_field):
                    continue
                lines.append(cls.mermaid_attribute(model_field))
            lines.append("    }")
            for model_field in cls.own_fields(model):
                if model_field.is_relation:
                    relations.append(cls.mermaid_relation(model_field, app_doc.label))
                    if model_field.related_model._meta.app_label != app_doc.label:
                        external.add(
                            cls.entity_name(model_field.related_model, app_doc.label)
                        )
            for parent in model._meta.parents:
                relations.append(
                    f"    {cls.entity_name(parent, app_doc.label)} ||--o| {name} "
                    f': "erbt von"'
                )
                if parent._meta.app_label != app_doc.label:
                    external.add(cls.entity_name(parent, app_doc.label))
        drawn = {cls.entity_name(model, app_doc.label) for model in models_to_draw}
        for name in sorted(external - drawn):
            lines.append(f"    {name} {{")
            lines.append("        string extern")
            lines.append("    }")
        lines.extend(relations)
        lines.append("```")
        return "\n".join(lines)

    @classmethod
    def model_docstring(cls, model) -> str:
        doc = (model.__doc__ or "").strip()
        if not doc or AUTO_DOCSTRING.match(doc):
            return ""
        return " ".join(doc.split())

    @classmethod
    def render_meta(cls, model) -> list[str]:
        meta = model._meta
        lines = []
        if meta.db_table:
            lines.append(f"- Tabelle: `{meta.db_table}`")
        for parent in meta.parents:
            lines.append(
                f"- Erbt von `{parent._meta.label}` (Multi-Table-Inheritance, "
                f"eigene Tabelle mit 1:1-Verweis)"
            )
        if meta.abstract is False and any(
            base.__name__ == "TapirModel" for base in model.__mro__
        ):
            lines.append(
                "- Basis: `TapirModel` (nanoid-ID, `created_at`, `updated_at`)"
            )
        if meta.ordering:
            lines.append(f"- Sortierung: `{', '.join(meta.ordering)}`")
        for together in meta.unique_together:
            lines.append(f"- Eindeutig zusammen: `{', '.join(together)}`")
        for constraint in meta.constraints:
            fields = getattr(constraint, "fields", ())
            condition = getattr(constraint, "condition", None)
            text = f"- Constraint `{constraint.name}`"
            if fields:
                text += f": eindeutig `{', '.join(fields)}`"
            if condition is not None:
                text += f" wenn `{condition}`"
            check = getattr(constraint, "condition", None) or getattr(
                constraint, "check", None
            )
            if not fields and check is not None:
                text += f": prüft `{check}`"
            lines.append(text)
        for index in meta.indexes:
            lines.append(f"- Index `{index.name}`: `{', '.join(index.fields)}`")
        return lines

    @classmethod
    def render_model(cls, model, app_titles: dict) -> str:
        lines = [f"### {model.__name__}", ""]
        verbose = str(model._meta.verbose_name)
        if verbose.lower() != model.__name__.lower():
            lines.append(f"**{verbose}**")
            lines.append("")
        docstring = cls.model_docstring(model)
        if docstring:
            lines.append(docstring)
            lines.append("")
        lines.extend(cls.render_meta(model))
        lines.append("")
        lines.append(
            "| Feld | Typ | Schlüssel | Pflicht | Default | Beschreibung | Beziehung |"
        )
        lines.append("|---|---|---|---|---|---|---|")
        for model_field in cls.own_fields(model):
            required = "nein" if model_field.null or model_field.blank else "ja"
            if model_field.many_to_many:
                required = "–"
            lines.append(
                "| `{name}` | {type} | {key} | {required} | {default} | {desc} | {rel} |".format(
                    name=model_field.name,
                    type=cls.field_type(model_field),
                    key=cls.field_key(model_field),
                    required=required,
                    default=cls.escape(cls.default_text(model_field)),
                    desc=cls.description_text(model_field),
                    rel=cls.escape(cls.relation_text(model_field, app_titles)),
                )
            )
        reverse = cls.reverse_relations(model, app_titles)
        if reverse:
            lines.append("")
            lines.append("Verweise von anderen Modellen: " + ", ".join(reverse))
        lines.append("")
        return "\n".join(lines)

    @classmethod
    def reverse_relations(cls, model, app_titles: dict) -> list[str]:
        result = []
        for relation in model._meta.related_objects:
            if relation.parent_link:
                continue
            source = relation.related_model
            if not source.__module__.startswith("tapir.") or cls.is_log_entry(source):
                continue
            result.append(
                f"{cls.page_link(source, app_titles)}.`{relation.field.name}`"
            )
        return sorted(set(result))

    @classmethod
    def render_app_page(cls, app_doc: AppDocumentation, app_titles: dict) -> str:
        lines = [
            GENERATED_NOTICE,
            f"# Datenmodell: {app_doc.title} (`tapir.{app_doc.label}`)",
            "",
            f"← [Datenmodell-Übersicht]({PAGE_PREFIX})",
            "",
        ]
        if app_doc.abstract:
            lines.extend([f"> **Abstract:** {app_doc.abstract}", ""])
        lines.append(
            f"{len(app_doc.models)} Modelle"
            + (
                f", {len(app_doc.log_entries)} Protokolleinträge"
                if app_doc.log_entries
                else ""
            )
            + "."
        )
        lines.append("")
        if app_doc.models:
            lines.extend(["## Beziehungen", ""])
            if len(app_doc.models) > MAX_MODELS_WITH_ALL_ATTRIBUTES:
                lines.extend(
                    [
                        "Wegen der Größe zeigt das Diagramm nur Schlüsselfelder "
                        "(PK, FK, UK); alle Felder stehen in den Tabellen darunter.",
                        "",
                    ]
                )
            lines.extend([cls.render_er_diagram(app_doc, app_doc.models), ""])
            lines.extend(["## Modelle", ""])
            for model in sorted(app_doc.models, key=lambda m: m.__name__):
                lines.append(cls.render_model(model, app_titles))
        if app_doc.log_entries:
            lines.extend(
                [
                    "## Protokolleinträge",
                    "",
                    "Alle erben von [log.LogEntry]"
                    f"({PAGE_PREFIX}-Protokoll#logentry) und speichern nur ihre "
                    "zusätzlichen Felder in einer eigenen Tabelle.",
                    "",
                ]
            )
            for model in sorted(app_doc.log_entries, key=lambda m: m.__name__):
                lines.append(cls.render_model(model, app_titles))
        return "\n".join(lines).rstrip() + "\n"

    @classmethod
    def cross_app_edges(cls, app_docs) -> dict:
        edges = defaultdict(int)
        for app_doc in app_docs:
            for model in app_doc.models:
                for model_field in cls.own_fields(model):
                    if not model_field.is_relation:
                        continue
                    target = model_field.related_model._meta.app_label
                    if target != app_doc.label:
                        edges[(app_doc.label, target)] += 1
                for parent in model._meta.parents:
                    target = parent._meta.app_label
                    if target != app_doc.label:
                        edges[(app_doc.label, target)] += 1
        return edges

    @classmethod
    def render_overview(cls, app_docs) -> str:
        edges = cls.cross_app_edges(app_docs)
        total_models = sum(len(doc.models) for doc in app_docs)
        total_logs = sum(len(doc.log_entries) for doc in app_docs)
        lines = [
            GENERATED_NOTICE,
            "# Datenmodell",
            "",
            "> **Abstract:** Tapir speichert alles in einer PostgreSQL-Datenbank, "
            f"verteilt auf {len(app_docs)} Django-Apps mit {total_models} Modellen und "
            f"{total_logs} Protokolleintrags-Typen. Im Zentrum stehen das Mitglied "
            "(`wirgarten.Member`, erbt von `accounts.TapirUser`), seine Verträge "
            "(`wirgarten.Subscription`) und Genossenschaftsanteile, die Produkte mit "
            "Preisen und Kapazitäten sowie die Verteilstationen. Neuere Apps hängen "
            "sich per Fremdschlüssel an diesen Kern an. Diese Seiten werden aus dem "
            "Code erzeugt und sind damit immer vollständig.",
            "",
            "## Konventionen",
            "",
            "- Neue Modelle erben von `tapir.core.models.TapirModel`: Primärschlüssel ist "
            "eine 10-stellige nanoid-Zeichenkette (`id`), dazu `created_at` und "
            "`updated_at`. Ältere Modelle in `tapir.wirgarten` nutzen teils noch "
            "Integer-IDs.",
            "- Geschäftslogik liegt nicht in den Modellen, sondern in Service-Klassen "
            "(`tapir/<app>/services/`).",
            "- Änderungen an Mitgliedern werden als Protokolleinträge "
            "([log.LogEntry](Development-Datenmodell-Protokoll#logentry)) "
            "gespeichert; jede App definiert dafür eigene Unterklassen.",
            "- Konfiguration liegt nicht in Modellen pro Thema, sondern als "
            "Schlüssel/Wert in [configuration.TapirParameter]"
            "(Development-Datenmodell-Konfiguration#tapirparameter).",
            "",
            "## Abhängigkeiten zwischen den Apps",
            "",
            "Pfeil = Fremdschlüssel oder Vererbung von → nach, Zahl = Anzahl der Verweise.",
            "",
            "```mermaid",
            "flowchart LR",
        ]
        for app_doc in app_docs:
            lines.append(f'    {app_doc.label}["{app_doc.title}"]')
        for (source, target), count in sorted(edges.items()):
            lines.append(f"    {source} -->|{count}| {target}")
        lines.extend(
            [
                "```",
                "",
                "## Apps",
                "",
                "| App | Modelle | Protokoll | Inhalt |",
                "|---|---|---|---|",
            ]
        )
        for app_doc in app_docs:
            abstract = app_doc.abstract.split(". ")[0].rstrip(".")
            lines.append(
                f"| [{app_doc.title}]({app_doc.page_name}) (`{app_doc.label}`) | "
                f"{len(app_doc.models)} | {len(app_doc.log_entries)} | {cls.escape(abstract)} |"
            )
        lines.extend(
            [
                "",
                "## Neu erzeugen",
                "",
                "```sh",
                "python manage.py generate_datamodel_docs --output docs/wiki",
                "```",
                "",
                "Die kurzen Beschreibungen je App stehen in "
                "`tapir/core/services/data_model_docs_descriptions.py`, Feldbeschreibungen "
                "kommen aus `verbose_name`, `help_text` und `choices` der Modelle, "
                "Modellbeschreibungen aus deren Docstring.",
            ]
        )
        return "\n".join(lines) + "\n"
