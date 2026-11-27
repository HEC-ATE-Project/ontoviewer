from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

pytest.importorskip("pyvis")

from ontoviewer.loader import load_ontology_closure
from ontoviewer.meeting import (
    MissingClass,
    MissingClassesError,
    PlacedMissingClass,
    load_missing_classes,
    place_missing_classes,
)
from ontoviewer.visualize import render_interactive_graph


def test_load_missing_classes_reads_french_headers_with_semicolons(tmp_path: Path) -> None:
    source = tmp_path / "manques.csv"
    # As saved by Excel in French: BOM, semicolons, accented header.
    source.write_bytes(
        "﻿nom;module;parent supposé\r\n"
        "ThreadedFeature;design;FunctionalSurface\r\n"
        "\r\n"
        "GaugeBlock;methods;\r\n"
        "threadedfeature;design;Part\r\n"
        ";design;Part\r\n".encode("utf-8")
    )

    assert load_missing_classes(source) == [
        MissingClass("ThreadedFeature", "design", "FunctionalSurface"),
        MissingClass("GaugeBlock", "methods", ""),
    ]


def test_load_missing_classes_accepts_english_headers_in_any_order(tmp_path: Path) -> None:
    source = tmp_path / "missing.csv"
    source.write_text("Parent,Name\nFeature,Thread\nFeature\n", encoding="utf-8")

    # Columns are found by name; the module column is optional, and a row too
    # short to hold a name is skipped.
    assert load_missing_classes(source) == [MissingClass("Thread", "", "Feature")]


def test_load_missing_classes_needs_a_name_column(tmp_path: Path) -> None:
    source = tmp_path / "bad.csv"
    source.write_text("ThreadedFeature;design;FunctionalSurface\n", encoding="utf-8")

    with pytest.raises(MissingClassesError, match='at least "nom"'):
        load_missing_classes(source)
    with pytest.raises(FileNotFoundError):
        load_missing_classes(tmp_path / "absent.csv")
    empty = tmp_path / "empty.csv"
    empty.write_text("", encoding="utf-8")
    assert load_missing_classes(empty) == []


MODULES = {"design": "onto/design", "methods": "onto/methods"}
CLASSES = {"feature": "ex:Feature", "datum": "ex:Datum", "part": "ex:Part"}
OWNERS = {"ex:Feature": "onto/design", "ex:Datum": "onto/methods", "ex:Part": "onto/design"}


def _place(proposed):
    return place_missing_classes(
        proposed,
        module_iris=MODULES,
        class_ids=CLASSES,
        class_owner=OWNERS,
        default_module_iri="onto/root",
    )


def test_place_missing_classes_resolves_module_and_parent() -> None:
    placed, warnings = _place(
        [
            MissingClass("Thread", "Design", "FEATURE"),
            # No module: inherited from the parent, here another proposal.
            MissingClass("MetricThread", "", "Thread"),
            # No module, existing parent in another module.
            MissingClass("GaugeBlock", "", "Datum"),
            MissingClass("Loose", "", ""),
        ]
    )

    assert warnings == []
    assert placed == [
        PlacedMissingClass("ghost:Thread", "Thread", "onto/design", "ex:Feature"),
        PlacedMissingClass("ghost:MetricThread", "MetricThread", "onto/design", "ghost:Thread"),
        PlacedMissingClass("ghost:GaugeBlock", "GaugeBlock", "onto/methods", "ex:Datum"),
        PlacedMissingClass("ghost:Loose", "Loose", "onto/root", None),
    ]


def test_place_missing_classes_reports_what_it_could_not_place() -> None:
    placed, warnings = _place(
        [
            MissingClass("Part", "design", ""),
            MissingClass("Orphan", "nowhere", "NoSuchParent"),
            MissingClass("A", "", "B"),
            MissingClass("B", "", "A"),
        ]
    )

    assert [item.name for item in placed] == ["Orphan", "A", "B"]
    assert placed[0] == PlacedMissingClass("ghost:Orphan", "Orphan", "onto/root", None)
    # A loop between proposals is cut where it is first met.
    assert placed[1].parent_id is None
    assert placed[2].parent_id == "ghost:A"
    assert warnings == [
        'Proposed class "Part" already exists in the ontology; skipped.',
        'Proposed class "Orphan": unknown parent "NoSuchParent"; drawn without a parent.',
        'Proposed class "Orphan": unknown module "nowhere"; placed with its parent, or in the root ontology.',
        'Proposed class "A": its parents form a loop; drawn without a parent.',
    ]


ONTOLOGY_TTL = """
@prefix : <http://example.org/gdt#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<http://example.org/gdt> a owl:Ontology .
:Feature a owl:Class ; rdfs:label "Feature" .
:Hole a owl:Class ; rdfs:subClassOf :Feature .
"""


def test_render_draws_proposed_classes_as_dashed_ghost_nodes(tmp_path: Path) -> None:
    ontology_file = tmp_path / "gdt.ttl"
    ontology_file.write_text(ONTOLOGY_TTL, encoding="utf-8")
    output_file = tmp_path / "graph.html"
    gdt = "http://example.org/gdt#"

    closure = load_ontology_closure(ontology_file, max_depth=0, rdf_format="turtle")
    stats = render_interactive_graph(
        closure,
        output_file,
        missing_classes=[
            MissingClass("Thread", "gdt", "feature"),
            MissingClass("MetricThread", "", "Thread"),
            MissingClass("Loose", "", ""),
            MissingClass("Hole", "", ""),
        ],
    )
    html = output_file.read_text(encoding="utf-8")
    nodes = {
        node["id"]: node
        for node in json.loads(re.search(r"nodes = new vis\.DataSet\((\[.*?\])\);", html, re.S).group(1))
    }
    edges = json.loads(re.search(r"edges = new vis\.DataSet\((\[.*?\])\);", html, re.S).group(1))

    # Proposals are drawn but never counted as classes of the ontology.
    assert stats["classes"] == 2
    assert stats["missing_classes"] == 3
    assert closure.errors == ['Proposed class "Hole" already exists in the ontology; skipped.']

    thread = nodes["ghost:Thread"]
    assert thread["isGhostNode"] is True and thread["isClassNode"] is True
    assert thread["shapeProperties"] == {"borderDashes": [6, 4]}
    assert thread["label"] == "Thread"
    assert thread["ontologyIri"] == "http://example.org/gdt"
    assert "isGhostNode" not in nodes[f"{gdt}Hole"]

    # In the family tree a proposal sits under its supposed parent, and a
    # proposal can itself be the parent of another one.
    assert "ghost:Thread" in nodes[f"{gdt}Feature"]["treeChildren"]
    assert thread["treeChildren"] == ["ghost:MetricThread"]
    assert thread["treeY"] > nodes[f"{gdt}Feature"]["treeY"]
    assert nodes["ghost:MetricThread"]["treeY"] > thread["treeY"]

    ghost_edges = {
        (edge["from"], edge["to"]): edge for edge in edges if edge.get("isGhostEdge")
    }
    assert set(ghost_edges) == {("ghost:Thread", f"{gdt}Feature"), ("ghost:MetricThread", "ghost:Thread")}
    assert all(edge["edgeType"] == "subclass" and edge["dashes"] == [6, 4] for edge in ghost_edges.values())
    # A proposal without a parent hangs from its module like a root class.
    assert any(
        edge.get("edgeType") == "ontology-membership" and edge["to"] == "ghost:Loose" for edge in edges
    )


def test_render_without_missing_classes_adds_no_ghost(tmp_path: Path) -> None:
    ontology_file = tmp_path / "gdt.ttl"
    ontology_file.write_text(ONTOLOGY_TTL, encoding="utf-8")
    output_file = tmp_path / "graph.html"

    closure = load_ontology_closure(ontology_file, max_depth=0, rdf_format="turtle")
    stats = render_interactive_graph(closure, output_file)

    assert stats["missing_classes"] == 0
    assert '"isGhostNode": true' not in output_file.read_text(encoding="utf-8")
