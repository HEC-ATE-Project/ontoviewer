from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

pytest.importorskip("pyvis")

from rdflib import Graph

from ontoviewer.loader import load_ontology_closure
from ontoviewer.meeting import (
    ONTOLOGY_SOURCE,
    IndividualRelation,
    collect_individual_relations,
    collect_individuals,
    find_bridge_edges,
    load_instance_files,
    primary_type,
)
from ontoviewer.visualize import render_interactive_graph

EX = "http://example.org/gdt#"
PART = "http://example.org/parts/valve#"

ONTOLOGY_TTL = f"""
@prefix : <{EX}> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<http://example.org/gdt> a owl:Ontology .
:Part a owl:Class ; rdfs:label "Part" .
:Feature a owl:Class ; rdfs:label "Feature" .
:Hole a owl:Class ; rdfs:subClassOf :Feature ; rdfs:label "Hole" .
:Specification a owl:Class ; rdfs:label "Specification" .
:has_feature a owl:ObjectProperty ; rdfs:label "has feature" ;
    rdfs:domain :Part ; rdfs:range :Feature .
:applies_to a owl:ObjectProperty ; rdfs:label "applies to" .
:builtin a owl:NamedIndividual, :Part ; rdfs:label "Built-in part" .
"""

VALVE_TTL = f"""
@prefix : <{EX}> .
@prefix valve: <{PART}> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

valve:body a owl:NamedIndividual, :Part ; rdfs:label "Valve body" ;
    :has_feature valve:bore .
valve:bore a owl:NamedIndividual, :Hole, :Feature ; rdfs:label "Bore" .
valve:spec a owl:NamedIndividual, :Specification ; :applies_to valve:bore ;
    rdfs:comment "a literal is not a relation" .
"""


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def _vis_dataset(html: str, name: str) -> list[dict]:
    match = re.search(rf"{name} = new vis\.DataSet\((\[.*?\])\);", html, re.S)
    assert match, f"{name} dataset not found"
    return json.loads(match.group(1))


def test_load_instance_files_keeps_files_apart_and_names_them(tmp_path: Path) -> None:
    first = _write(tmp_path / "valve.ttl", VALVE_TTL)
    other_dir = tmp_path / "other"
    other_dir.mkdir()
    second = _write(other_dir / "valve.ttl", VALVE_TTL)

    loaded = load_instance_files([first, second])

    # Same base name twice: the second one is renamed so a view can target it.
    assert [item.name for item in loaded] == ["valve.ttl", "valve-2.ttl"]
    assert all(len(item.graph) > 0 for item in loaded)


def test_load_instance_files_reports_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="nope.ttl"):
        load_instance_files([tmp_path / "nope.ttl"])


def test_load_instance_files_falls_back_to_the_given_format(tmp_path: Path) -> None:
    # A Turtle file with an extension rdflib cannot map to a parser.
    odd = _write(tmp_path / "valve.instances", VALVE_TTL)

    loaded = load_instance_files([odd], rdf_format="turtle")

    assert loaded[0].name == "valve.instances"
    assert len(loaded[0].graph) > 0


def test_collect_individuals_merges_types_and_remembers_sources(tmp_path: Path) -> None:
    ontology = Graph().parse(data=ONTOLOGY_TTL, format="turtle")
    instance_files = load_instance_files([_write(tmp_path / "valve.ttl", VALVE_TTL)])
    classes = {f"{EX}Part", f"{EX}Feature", f"{EX}Hole", f"{EX}Specification"}

    individuals = collect_individuals([ontology], instance_files, classes)

    assert set(individuals) == {f"{EX}builtin", f"{PART}body", f"{PART}bore", f"{PART}spec"}
    assert individuals[f"{EX}builtin"].sources == {ONTOLOGY_SOURCE}
    assert individuals[f"{PART}body"].sources == {"valve.ttl"}
    assert individuals[f"{PART}body"].label == "Valve body"
    assert individuals[f"{PART}bore"].types == {f"{EX}Hole", f"{EX}Feature"}
    # No annotation label: left empty for the caller to fall back on the IRI.
    assert individuals[f"{PART}spec"].label == ""


def test_collect_individual_relations_keeps_only_links_between_individuals(tmp_path: Path) -> None:
    graph = Graph().parse(data=VALVE_TTL, format="turtle")
    known = {f"{PART}body", f"{PART}bore", f"{PART}spec"}

    relations = collect_individual_relations([graph], known)

    assert relations == {
        IndividualRelation(f"{PART}body", f"{PART}bore", f"{EX}has_feature"),
        IndividualRelation(f"{PART}spec", f"{PART}bore", f"{EX}applies_to"),
    }


def test_primary_type_prefers_the_most_specific_class() -> None:
    levels = {"Feature": 1, "Hole": 2, "Slot": 2}

    assert primary_type({"Feature", "Hole"}, levels) == "Hole"
    # Equal depth: the IRI decides, so the choice is stable.
    assert primary_type({"Slot", "Hole"}, levels) == "Hole"
    assert primary_type(set(), levels) is None


def test_find_bridge_edges_keeps_edges_crossing_a_module_boundary() -> None:
    owner = {"Part": "design", "Zone": "design", "Datum": "methods", "Deviation": "characteristics"}
    edges = [
        ("Part", "Zone"),  # same module
        ("Part", "Datum"),  # design -> methods
        ("Datum", "Deviation"),  # methods -> characteristics
        ("Part", "Unknown"),  # an end nobody owns
    ]

    assert find_bridge_edges(edges, owner) == {("Part", "Datum"), ("Datum", "Deviation")}


def test_render_draws_individuals_in_graph_and_tree_views(tmp_path: Path) -> None:
    ontology_file = _write(tmp_path / "gdt.ttl", ONTOLOGY_TTL)
    instance_files = load_instance_files([_write(tmp_path / "valve.ttl", VALVE_TTL)])
    output_file = tmp_path / "graph.html"

    closure = load_ontology_closure(ontology_file, max_depth=0, rdf_format="turtle")
    stats = render_interactive_graph(closure, output_file, instance_files=instance_files)
    html = output_file.read_text(encoding="utf-8")

    assert stats["classes"] == 4
    assert stats["individuals"] == 4
    assert stats["individual_relations"] == 2

    nodes = {node["id"]: node for node in _vis_dataset(html, "nodes")}
    edges = _vis_dataset(html, "edges")

    bore = nodes[f"{PART}bore"]
    assert bore["isIndividualNode"] is True
    assert bore["shape"] == "diamond"
    assert bore["label"] == "Bore"
    assert bore["instanceSources"] == ["valve.ttl"]
    assert bore["instanceTypes"] == [f"{EX}Feature", f"{EX}Hole"]
    assert nodes[f"{EX}builtin"]["instanceSources"] == [ONTOLOGY_SOURCE]
    # Classes are untouched by the individual styling.
    assert "isIndividualNode" not in nodes[f"{EX}Hole"]

    # In the family tree the individual is a leaf under its most specific type.
    assert f"{PART}bore" in nodes[f"{EX}Hole"]["treeChildren"]
    assert f"{PART}bore" not in nodes[f"{EX}Feature"]["treeChildren"]
    assert bore["treeY"] > nodes[f"{EX}Hole"]["treeY"]

    type_edges = {
        (edge["from"], edge["to"]): edge for edge in edges if edge.get("edgeType") == "instance-type"
    }
    assert set(type_edges) == {
        (f"{EX}builtin", f"{EX}Part"),
        (f"{PART}body", f"{EX}Part"),
        (f"{PART}bore", f"{EX}Hole"),
        (f"{PART}bore", f"{EX}Feature"),
        (f"{PART}spec", f"{EX}Specification"),
    }
    assert type_edges[(f"{PART}bore", f"{EX}Hole")]["treePrimaryType"] is True
    assert type_edges[(f"{PART}bore", f"{EX}Feature")]["treePrimaryType"] is False

    relation_edges = {
        (edge["from"], edge["to"]): edge
        for edge in edges
        if edge.get("edgeType") == "instance-property"
    }
    assert set(relation_edges) == {(f"{PART}body", f"{PART}bore"), (f"{PART}spec", f"{PART}bore")}
    assert relation_edges[(f"{PART}body", f"{PART}bore")]["humanLabel"] == "has feature"
    assert relation_edges[(f"{PART}body", f"{PART}bore")]["rawLabel"] == "has_feature"

    assert '"instanceSources": ["valve.ttl"]' in html
    assert "ontoviewerSetInstanceSource" in html


def test_render_without_instance_files_still_lists_ontology_individuals(tmp_path: Path) -> None:
    ontology_file = _write(tmp_path / "gdt.ttl", ONTOLOGY_TTL)
    output_file = tmp_path / "graph.html"

    closure = load_ontology_closure(ontology_file, max_depth=0, rdf_format="turtle")
    stats = render_interactive_graph(closure, output_file)
    nodes = {node["id"]: node for node in _vis_dataset(output_file.read_text(encoding="utf-8"), "nodes")}

    assert stats["individuals"] == 1
    assert nodes[f"{EX}builtin"]["isIndividualNode"] is True


MODULAR_ROOT_TTL = """
@prefix : <http://example.org/mod#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<http://example.org/mod/root> a owl:Ontology ;
    owl:imports <design.ttl>, <methods.ttl>, <bridge.ttl> .
"""

MODULAR_DESIGN_TTL = """
@prefix : <http://example.org/mod#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<http://example.org/mod/design> a owl:Ontology .
:Part a owl:Class .
:Specification a owl:Class .
:specifies a owl:ObjectProperty ; rdfs:domain :Specification ; rdfs:range :Part .
"""

MODULAR_METHODS_TTL = """
@prefix : <http://example.org/mod#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .

<http://example.org/mod/methods> a owl:Ontology .
:Datum a owl:Class .
"""

MODULAR_BRIDGE_TTL = """
@prefix : <http://example.org/mod#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<http://example.org/mod/bridge> a owl:Ontology .
:references a owl:ObjectProperty ; rdfs:domain :Specification ; rdfs:range :Datum .
"""

MODULAR_INSTANCES_TTL = """
@prefix : <http://example.org/mod#> .
@prefix p: <http://example.org/mod/piece#> .

p:spec a :Specification ; :references p:datum ; :specifies p:part .
p:datum a :Datum .
p:part a :Part .
"""


def test_render_flags_relations_that_cross_a_module_boundary(tmp_path: Path) -> None:
    root_file = _write(tmp_path / "root.ttl", MODULAR_ROOT_TTL)
    _write(tmp_path / "design.ttl", MODULAR_DESIGN_TTL)
    _write(tmp_path / "methods.ttl", MODULAR_METHODS_TTL)
    _write(tmp_path / "bridge.ttl", MODULAR_BRIDGE_TTL)
    instance_files = load_instance_files([_write(tmp_path / "piece.ttl", MODULAR_INSTANCES_TTL)])
    output_file = tmp_path / "graph.html"
    mod = "http://example.org/mod#"
    piece = "http://example.org/mod/piece#"

    closure = load_ontology_closure(root_file, max_depth=1, rdf_format="turtle")
    stats = render_interactive_graph(closure, output_file, instance_files=instance_files)
    edges = _vis_dataset(output_file.read_text(encoding="utf-8"), "edges")

    # Specification -> Datum joins design and methods, and so does the matching
    # link between their individuals; Specification -> Part stays inside design.
    assert stats["bridges"] == 2

    def relation(source: str, target: str, edge_type: str) -> dict:
        found = [
            edge
            for edge in edges
            if edge.get("edgeType") == edge_type and (edge["from"], edge["to"]) == (source, target)
        ]
        assert len(found) == 1
        return found[0]

    assert relation(f"{mod}Specification", f"{mod}Datum", "property")["isBridge"] is True
    assert relation(f"{mod}Specification", f"{mod}Part", "property")["isBridge"] is False
    assert relation(f"{piece}spec", f"{piece}datum", "instance-property")["isBridge"] is True
    assert relation(f"{piece}spec", f"{piece}part", "instance-property")["isBridge"] is False

    # Every family-tree segment of a relation carries the same filter keys.
    segments = [edge for edge in edges if edge.get("treeOnly") and edge.get("treeSemanticType") == "property"]
    assert segments
    by_key = {}
    for segment in segments:
        by_key.setdefault(segment["treePropertyKey"], set()).add(segment["isBridge"])
        assert segment["semanticFrom"] == f"{mod}Specification"
    assert by_key == {"references": {True}, "specifies": {False}}
