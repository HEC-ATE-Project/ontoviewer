"""Data preparation for expert-committee sessions.

Everything a review meeting layers on top of a plain render lives here: the
instance files that populate the ontology with one part each, the saved views
the presenter steps through, the cross-module "bridge" relations, the proposed
missing classes, and the capture-grid CSV the annotations are exported to.

The module only prepares data. The browser does all the switching, so a
rendered HTML file never needs Python again once it is in the meeting room.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from rdflib import Graph, URIRef
from rdflib.namespace import OWL, RDF

from ontoviewer.labels import preferred_annotation_label
from ontoviewer.mandala import extract_individuals

# Individuals asserted inside the ontology files themselves carry this source
# name; individuals from an instance file carry that file's name.
ONTOLOGY_SOURCE = ""


@dataclass(slots=True)
class InstanceFile:
    """One parsed file of individuals, e.g. the instantiation of a single part."""

    name: str
    graph: Graph


@dataclass(slots=True)
class Individual:
    iri: str
    label: str
    types: Set[str] = field(default_factory=set)
    sources: Set[str] = field(default_factory=set)


@dataclass(frozen=True, slots=True)
class IndividualRelation:
    """An object-property assertion between two individuals."""

    source_iri: str
    target_iri: str
    property_iri: str


def load_instance_files(
    paths: Iterable[Path],
    *,
    rdf_format: Optional[str] = None,
) -> List[InstanceFile]:
    """Parse instance files, keeping each one separate so views can pick one.

    The format is guessed from the file extension first; ``rdf_format`` is only
    a fallback, because it describes the ontology file and instance files are
    routinely written in another syntax. ``owl:imports`` are not followed: the
    ontology is already loaded, the file only has to bring individuals.

    Two files sharing a base name get distinct source names, since the name is
    what a saved view uses to select them.
    """
    loaded: List[InstanceFile] = []
    used_names: Set[str] = set()
    for raw_path in paths:
        path = Path(raw_path)
        if not path.exists():
            raise FileNotFoundError(f"Instance file does not exist: {path}")
        graph = Graph()
        try:
            graph.parse(str(path))
        except Exception:
            if not rdf_format:
                raise
            graph = Graph()
            graph.parse(str(path), format=rdf_format)

        name = path.name
        suffix = 2
        while name in used_names:
            name = f"{path.stem}-{suffix}{path.suffix}"
            suffix += 1
        used_names.add(name)
        loaded.append(InstanceFile(name=name, graph=graph))
    return loaded


def collect_individuals(
    ontology_graphs: Iterable[Graph],
    instance_files: Sequence[InstanceFile],
    class_nodes: Set[str],
) -> Dict[str, Individual]:
    """Merge the individuals of the ontology and of every instance file.

    An individual described in several places keeps the union of its types and
    remembers every source that mentions it, so hiding one part's file does not
    hide an individual another visible file also declares.
    """
    individuals: Dict[str, Individual] = {}

    def absorb(graph: Graph, source: str) -> None:
        for iri, types in extract_individuals(graph, class_nodes).items():
            entry = individuals.get(iri)
            if entry is None:
                entry = Individual(iri=iri, label="")
                individuals[iri] = entry
            entry.types.update(types)
            entry.sources.add(source)
            if not entry.label:
                entry.label = preferred_annotation_label(graph, iri) or ""

    for graph in ontology_graphs:
        absorb(graph, ONTOLOGY_SOURCE)
    for instance_file in instance_files:
        absorb(instance_file.graph, instance_file.name)
    return individuals


def collect_individual_relations(
    graphs: Iterable[Graph],
    individual_iris: Set[str],
) -> Set[IndividualRelation]:
    """Object-property assertions linking two known individuals.

    ``rdf:type`` is excluded (it is drawn as its own edge kind), as are
    ``owl:sameAs``-style identity statements, which say nothing about the part.
    """
    skipped = {RDF.type, OWL.sameAs, OWL.differentFrom}
    relations: Set[IndividualRelation] = set()
    for graph in graphs:
        for subject, predicate, obj in graph:
            if predicate in skipped:
                continue
            if not isinstance(subject, URIRef) or not isinstance(obj, URIRef):
                continue
            source_iri, target_iri = str(subject), str(obj)
            if source_iri in individual_iris and target_iri in individual_iris:
                relations.add(IndividualRelation(source_iri, target_iri, str(predicate)))
    return relations


def primary_type(types: Iterable[str], class_level: Mapping[str, int]) -> Optional[str]:
    """The type an individual hangs under in the family tree.

    The most specific asserted type wins (deepest in the hierarchy), with the
    IRI as a tie-break so the choice is stable from one render to the next.
    """
    candidates = sorted(types)
    if not candidates:
        return None
    return min(candidates, key=lambda iri: (-class_level.get(iri, 0), iri))


def find_bridge_edges(
    edges: Iterable[Tuple[str, str]],
    owner: Mapping[str, str],
) -> Set[Tuple[str, str]]:
    """Edges whose two ends belong to different modules.

    ``owner`` maps a node to the ontology (module) it belongs to. An end with no
    known owner cannot be said to cross a module boundary, so it never counts.
    """
    bridges: Set[Tuple[str, str]] = set()
    for source, target in edges:
        source_owner = owner.get(source)
        target_owner = owner.get(target)
        if source_owner and target_owner and source_owner != target_owner:
            bridges.add((source, target))
    return bridges


# ---------------------------------------------------------------------------
# Saved views ("scénarios")
# ---------------------------------------------------------------------------

VIEW_TYPES = {
    "graph": "graph",
    "graphe": "graph",
    "tree": "tree",
    "arbre": "tree",
    "family-tree": "tree",
    "mandala": "mandala",
}
EDGE_MODES = ("all", "none", "bridges")
MAX_HIGHLIGHT_DEPTH = 2
# Committees whose name can be recognised inside a view name such as
# "Vanne · Conception" when the view does not state its committee explicitly.
KNOWN_COMMITTEES = ("conception", "fabrication", "métrologie", "metrologie")
VIEW_NAME_SEPARATOR = "·"


class ViewsError(ValueError):
    """The views file is not usable; the message says which view and why."""


def load_views(path: Path) -> List[Dict[str, object]]:
    """Read and validate a views JSON file. See :func:`parse_views`."""
    import json

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Views file does not exist: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ViewsError(f"{path.name} is not valid JSON: {exc}") from exc
    return parse_views(data)


def parse_views(data: object) -> List[Dict[str, object]]:
    """Validate saved views and return them in the shape the page consumes.

    Accepts ``{"views": [...]}`` or a bare list. Each view becomes::

        {"name", "committee", "piece", "type",
         "modules": {"expanded": [...], "collapsed": [...]},
         "instances": [...] or None,      # None = every loaded instance file
         "highlight": [...], "depth": 0..2,
         "edges": {"mode": "all"|"none"|"bridges"|"list", "properties": [...]},
         "sectors": [...]}

    Names (modules, classes, individuals, properties, files) are kept as
    written: the browser resolves them, and :func:`check_views` reports the
    ones that match nothing.
    """
    if isinstance(data, dict):
        data = data.get("views")
    if not isinstance(data, list):
        raise ViewsError('The views file must hold a list of views, or {"views": [...]}.')

    views: List[Dict[str, object]] = []
    seen_names: Set[str] = set()
    for position, raw in enumerate(data, start=1):
        where = f"View #{position}"
        if not isinstance(raw, dict):
            raise ViewsError(f"{where} must be an object.")
        name = raw.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ViewsError(f'{where} needs a non-empty "name".')
        name = name.strip()
        where = f'View "{name}"'
        if name in seen_names:
            raise ViewsError(f"{where} is defined twice; view names must be unique.")
        seen_names.add(name)

        raw_type = str(raw.get("type", "graph")).strip().lower()
        if raw_type not in VIEW_TYPES:
            raise ViewsError(
                f'{where}: unknown type "{raw.get("type")}" (use graph, tree or mandala).'
            )

        depth = raw.get("depth", 1)
        if isinstance(depth, bool) or not isinstance(depth, int) or not 0 <= depth <= MAX_HIGHLIGHT_DEPTH:
            raise ViewsError(f'{where}: "depth" must be 0, 1 or 2.')

        modules = raw.get("modules") or {}
        if not isinstance(modules, dict):
            raise ViewsError(f'{where}: "modules" must be an object with "expanded" and/or "collapsed".')
        unknown_module_keys = set(modules) - {"expanded", "collapsed"}
        if unknown_module_keys:
            raise ViewsError(
                f'{where}: unknown key(s) in "modules": {", ".join(sorted(unknown_module_keys))}.'
            )

        committee, piece = _committee_and_piece(name)
        views.append(
            {
                "name": name,
                "committee": _optional_text(raw.get("committee"), where, "committee") or committee,
                "piece": _optional_text(raw.get("piece"), where, "piece") or piece,
                "type": VIEW_TYPES[raw_type],
                "modules": {
                    "expanded": _name_list(modules.get("expanded"), where, "modules.expanded"),
                    "collapsed": _name_list(modules.get("collapsed"), where, "modules.collapsed"),
                },
                "instances": _instances(raw.get("instances"), where),
                "highlight": _name_list(raw.get("highlight"), where, "highlight"),
                "depth": depth,
                "edges": _edges(raw.get("edges", "all"), where),
                "sectors": _name_list(raw.get("sectors"), where, "sectors"),
            }
        )
    return views


def _optional_text(value: object, where: str, key: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ViewsError(f'{where}: "{key}" must be a string.')
    return value.strip()


def _name_list(value: object, where: str, key: str) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ViewsError(f'{where}: "{key}" must be a list of names.')
    return [item.strip() for item in value if item.strip()]


def _instances(value: object, where: str) -> Optional[List[str]]:
    if isinstance(value, str) and value.strip().lower() in {"*", "all"}:
        return None
    return _name_list(value, where, "instances")


def _edges(value: object, where: str) -> Dict[str, object]:
    if isinstance(value, str):
        mode = value.strip().lower()
        if mode not in EDGE_MODES:
            raise ViewsError(
                f'{where}: "edges" must be "all", "none", "bridges" or a list of property names.'
            )
        return {"mode": mode, "properties": []}
    return {"mode": "list", "properties": _name_list(value, where, "edges")}


def _committee_and_piece(view_name: str) -> Tuple[str, str]:
    """Guess committee and piece from a name like "Vanne · Conception".

    Whichever side names a known committee is the committee; failing that the
    convention is piece first, committee second. A name without the separator
    gives neither.
    """
    parts = [part.strip() for part in view_name.split(VIEW_NAME_SEPARATOR) if part.strip()]
    if len(parts) != 2:
        return "", ""
    first, second = parts
    if first.lower() in KNOWN_COMMITTEES and second.lower() not in KNOWN_COMMITTEES:
        return first, second
    return second, first


def check_views(
    views: Sequence[Mapping[str, object]],
    *,
    modules: Iterable[str],
    node_names: Iterable[str],
    instance_sources: Iterable[str],
    properties: Iterable[str],
    mandala_available: bool = True,
) -> List[str]:
    """List the references in ``views`` that match nothing in the render.

    Matching is case-insensitive, like in the browser. A typo in a views file
    would otherwise only show up as a silently empty view during the meeting.
    """
    known_modules = _lowered(modules)
    known_nodes = _lowered(node_names)
    known_sources = _lowered(instance_sources)
    known_sources |= {Path(name).stem for name in known_sources}
    known_properties = _lowered(properties)

    warnings: List[str] = []

    def report(view: Mapping[str, object], kind: str, names: Iterable[str], known: Set[str]) -> None:
        missing = [name for name in names if name.lower() not in known]
        if missing:
            warnings.append(f'View "{view["name"]}": unknown {kind}: {", ".join(missing)}.')

    for view in views:
        view_modules = view["modules"]
        assert isinstance(view_modules, Mapping)
        report(view, "module(s)", [*view_modules["expanded"], *view_modules["collapsed"]], known_modules)
        if view["instances"] is not None:
            report(view, "instance file(s)", view["instances"], known_sources)  # type: ignore[arg-type]
        report(view, "class(es) or individual(s) to highlight", view["highlight"], known_nodes)  # type: ignore[arg-type]
        report(view, "mandala sector(s)", view["sectors"], known_nodes)  # type: ignore[arg-type]
        edges = view["edges"]
        assert isinstance(edges, Mapping)
        report(view, "relation(s)", edges["properties"], known_properties)
        if view["type"] == "mandala" and not mandala_available:
            warnings.append(
                f'View "{view["name"]}": the mandala view is disabled, the graph view will be shown instead.'
            )
    return warnings


def _lowered(names: Iterable[str]) -> Set[str]:
    return {name.lower() for name in names if name}


# ---------------------------------------------------------------------------
# Capture grid (annotations taken during the session)
# ---------------------------------------------------------------------------
#
# The page writes the CSV itself, since it has to work in a room with no server.
# The vocabulary and the column order are defined once, here, and handed to the
# page; the functions below are the reference the page's export mirrors.

CAPTURE_GRID_COLUMNS = (
    "ID",
    "Comité",
    "Pièce",
    "Élément",
    "Classe(s) OntoGDT",
    "Statut",
    "Jugement",
    "Type",
    "Description",
    "Gravité",
    "Priorité",
)
# Statut: can OntoGDT express this element at all? (feeds coverage)
CAPTURE_STATUSES = ("exprimable", "en partie", "non")
# Jugement: is what is shown correct? (feeds accuracy, and the D2 score)
CAPTURE_JUDGEMENTS = ("juste", "ambigu", "faux")
CAPTURE_TYPES = ("élément", "vocabulaire", "pont", "règle")
# Gravité: only ranks the fixes after the session, it enters no score.
CAPTURE_SEVERITIES = ("bloquant", "important", "confort")
CAPTURE_CSV_DELIMITER = ";"
# A cell starting with one of these is read as a formula by spreadsheets.
_FORMULA_PREFIXES = ("=", "+", "-", "@")


def capture_grid_vocabulary() -> Dict[str, object]:
    """The grid's columns and allowed values, as embedded in the page."""
    return {
        "columns": list(CAPTURE_GRID_COLUMNS),
        "statuses": list(CAPTURE_STATUSES),
        "judgements": list(CAPTURE_JUDGEMENTS),
        "types": list(CAPTURE_TYPES),
        "severities": list(CAPTURE_SEVERITIES),
        "delimiter": CAPTURE_CSV_DELIMITER,
    }


def annotation_id_prefix(committee: str) -> str:
    """Initial of the committee, unaccented and upper-cased: C, F, M...

    A committee whose name does not start with a letter (or no committee) gets X.
    """
    import unicodedata

    stripped = unicodedata.normalize("NFD", committee or "").strip()
    initial = stripped[:1].upper()
    return initial if "A" <= initial <= "Z" else "X"


def annotation_id(committee: str, number: int) -> str:
    """``C-01``, ``F-12``...: committee initial and a two-digit sequence number."""
    return f"{annotation_id_prefix(committee)}-{number:02d}"


def _csv_cell(value: object) -> str:
    text = "" if value is None else str(value)
    # A comment such as "- manque le diamètre" would otherwise open as a broken
    # formula in Excel; a leading space keeps it text and stays invisible.
    if text.startswith(_FORMULA_PREFIXES):
        text = " " + text
    return text


def capture_grid_rows(annotations: Iterable[Mapping[str, object]]) -> List[List[str]]:
    """One row per annotation, in the capture grid's column order.

    Each annotation is a mapping with ``id``, ``committee``, ``piece``,
    ``element``, ``classes`` (a list, or text), ``status``, ``judgement``,
    ``type``, ``description`` and ``severity``. "Priorité" is always left
    empty: after the session it receives the number of experts who listed the
    element among the three priorities of their scoring sheet.
    """
    rows: List[List[str]] = []
    for annotation in annotations:
        classes = annotation.get("classes", "")
        if not isinstance(classes, str):
            classes = ", ".join(str(item) for item in (classes or []))  # type: ignore[union-attr]
        rows.append(
            [
                _csv_cell(annotation.get("id")),
                _csv_cell(annotation.get("committee")),
                _csv_cell(annotation.get("piece")),
                _csv_cell(annotation.get("element")),
                _csv_cell(classes),
                _csv_cell(annotation.get("status")),
                _csv_cell(annotation.get("judgement")),
                _csv_cell(annotation.get("type")),
                _csv_cell(annotation.get("description")),
                _csv_cell(annotation.get("severity")),
                "",
            ]
        )
    return rows


def capture_grid_csv(annotations: Iterable[Mapping[str, object]]) -> str:
    """The capture grid as CSV text: ``;`` separated, CRLF lines, header first.

    The text does not include the byte-order mark; :func:`write_capture_grid`
    adds it when writing the file.
    """
    import csv
    import io

    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=CAPTURE_CSV_DELIMITER, lineterminator="\r\n")
    writer.writerow(CAPTURE_GRID_COLUMNS)
    writer.writerows(capture_grid_rows(annotations))
    return buffer.getvalue()


def write_capture_grid(path: Path, annotations: Iterable[Mapping[str, object]]) -> None:
    """Write the capture grid as UTF-8 with BOM, so French Excel opens it directly."""
    Path(path).write_text(capture_grid_csv(annotations), encoding="utf-8-sig", newline="")


def d2_score(judgements: Iterable[str]) -> Optional[float]:
    """Provisional D2 score: ``5 x (J + 0.5 A) / (J + A + F)``, or None without data."""
    counts = {name: 0 for name in CAPTURE_JUDGEMENTS}
    for judgement in judgements:
        if judgement in counts:
            counts[judgement] += 1
    total = sum(counts.values())
    if total == 0:
        return None
    return 5 * (counts["juste"] + 0.5 * counts["ambigu"]) / total


# ---------------------------------------------------------------------------
# Proposed missing classes ("ghost" nodes)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class MissingClass:
    """A class the ontology lacks, proposed so experts can react to it."""

    name: str
    module: str = ""
    parent: str = ""


class MissingClassesError(ValueError):
    """The missing-classes CSV is not usable; the message says why."""


_MISSING_NAME_HEADERS = {"nom", "name", "classe", "class"}
_MISSING_MODULE_HEADERS = {"module"}
_MISSING_PARENT_HEADERS = {"parent", "parent suppose", "parent_suppose", "supposed parent", "parent class"}


def _header_key(text: str) -> str:
    import unicodedata

    decomposed = unicodedata.normalize("NFD", text or "")
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).strip().lower()


def load_missing_classes(path: Path) -> List[MissingClass]:
    """Read proposed classes from a CSV with columns name, module, parent.

    The header row is required; French or English column names are accepted
    (``nom``/``name``, ``module``, ``parent supposé``/``parent``), in any order,
    separated by commas, semicolons or tabs. Only the name is mandatory. Blank
    lines and repeated names are skipped.
    """
    import csv

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Missing-classes file does not exist: {path}")
    text = path.read_text(encoding="utf-8-sig")
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return []

    delimiter = max((";", ",", "\t"), key=lines[0].count)
    rows = list(csv.reader(lines, delimiter=delimiter))
    header = [_header_key(cell) for cell in rows[0]]

    def column(names: Set[str]) -> Optional[int]:
        for index, cell in enumerate(header):
            if cell in names:
                return index
        return None

    name_column = column(_MISSING_NAME_HEADERS)
    if name_column is None:
        raise MissingClassesError(
            f'{path.name}: the first line must name the columns, with at least "nom" (or "name"); '
            f"found: {', '.join(rows[0]) or 'nothing'}."
        )
    module_column = column(_MISSING_MODULE_HEADERS)
    parent_column = column(_MISSING_PARENT_HEADERS)

    def cell(row: List[str], index: Optional[int]) -> str:
        return row[index].strip() if index is not None and index < len(row) else ""

    proposed: List[MissingClass] = []
    seen: Set[str] = set()
    for row in rows[1:]:
        name = cell(row, name_column)
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        proposed.append(
            MissingClass(name=name, module=cell(row, module_column), parent=cell(row, parent_column))
        )
    return proposed


@dataclass(frozen=True, slots=True)
class PlacedMissingClass:
    """A proposed class resolved against the render: where it goes, under what."""

    node_id: str
    name: str
    module_iri: str
    parent_id: Optional[str]


def place_missing_classes(
    proposed: Sequence[MissingClass],
    *,
    module_iris: Mapping[str, str],
    class_ids: Mapping[str, str],
    class_owner: Mapping[str, str],
    default_module_iri: str,
) -> Tuple[List[PlacedMissingClass], List[str]]:
    """Attach each proposed class to a module and, when it resolves, a parent.

    ``module_iris`` and ``class_ids`` map lower-cased names to ontology IRIs and
    class IRIs. A parent may be an existing class or another proposed class. A
    proposal without a module inherits its parent's; one that names an unknown
    module or parent is still drawn (in the default module, without a parent)
    and reported, so a typo never silently drops a proposal. A proposal whose
    name is already a class of the ontology is skipped: it is not missing.
    """
    warnings: List[str] = []
    kept = []
    for item in proposed:
        if item.name.lower() in class_ids:
            warnings.append(f'Proposed class "{item.name}" already exists in the ontology; skipped.')
            continue
        kept.append(item)

    ghost_ids = {item.name.lower(): f"ghost:{item.name}" for item in kept}
    module_of: Dict[str, str] = {}
    parent_of: Dict[str, Optional[str]] = {}

    for item in kept:
        node_id = ghost_ids[item.name.lower()]
        parent_id: Optional[str] = None
        if item.parent:
            parent_key = item.parent.lower()
            parent_id = class_ids.get(parent_key) or ghost_ids.get(parent_key)
            if parent_id is None or parent_id == node_id:
                parent_id = None
                warnings.append(
                    f'Proposed class "{item.name}": unknown parent "{item.parent}"; drawn without a parent.'
                )
        parent_of[node_id] = parent_id

        module_iri = ""
        if item.module:
            module_iri = module_iris.get(item.module.lower(), "")
            if not module_iri:
                warnings.append(
                    f'Proposed class "{item.name}": unknown module "{item.module}"; '
                    "placed with its parent, or in the root ontology."
                )
        module_of[node_id] = module_iri

    def resolve_module(node_id: str, trail: Set[str]) -> str:
        if module_of.get(node_id):
            return module_of[node_id]
        parent_id = parent_of.get(node_id)
        if parent_id is None or parent_id in trail:
            return default_module_iri
        if parent_id in parent_of:  # the parent is itself a proposal
            return resolve_module(parent_id, trail | {node_id})
        return class_owner.get(parent_id, default_module_iri)

    placed = [
        PlacedMissingClass(
            node_id=ghost_ids[item.name.lower()],
            name=item.name,
            module_iri=resolve_module(ghost_ids[item.name.lower()], set()),
            parent_id=parent_of[ghost_ids[item.name.lower()]],
        )
        for item in kept
    ]
    return _without_parent_cycles(placed, warnings), warnings


def _without_parent_cycles(
    placed: List[PlacedMissingClass], warnings: List[str]
) -> List[PlacedMissingClass]:
    """Detach proposals whose parents loop back on themselves (A under B under A)."""
    parent_of = {item.node_id: item.parent_id for item in placed}
    result: List[PlacedMissingClass] = []
    for item in placed:
        seen = {item.node_id}
        cursor = item.parent_id
        looped = False
        while cursor is not None and cursor in parent_of:
            if cursor in seen:
                looped = True
                break
            seen.add(cursor)
            cursor = parent_of[cursor]
        if looped:
            warnings.append(
                f'Proposed class "{item.name}": its parents form a loop; drawn without a parent.'
            )
            parent_of[item.node_id] = None
            result.append(PlacedMissingClass(item.node_id, item.name, item.module_iri, None))
        else:
            result.append(item)
    return result
