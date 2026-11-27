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
