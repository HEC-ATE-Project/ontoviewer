from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

pytest.importorskip("pyvis")

from ontoviewer.loader import load_ontology_closure
from ontoviewer.meeting import ViewsError, check_views, load_instance_files, load_views, parse_views
from ontoviewer.visualize import render_interactive_graph


def test_parse_views_normalises_a_full_view() -> None:
    views = parse_views(
        {
            "views": [
                {
                    "name": "Vanne · Conception",
                    "type": "Arbre",
                    "modules": {"expanded": ["design", "core"], "collapsed": ["manufacturing"]},
                    "instances": "vanne.ttl",
                    "highlight": ["FunctionalSurface", "Alésage"],
                    "depth": 2,
                    "edges": ["has_part", "specified by"],
                }
            ]
        }
    )

    assert views == [
        {
            "name": "Vanne · Conception",
            "committee": "Conception",
            "piece": "Vanne",
            "type": "tree",
            "modules": {"expanded": ["design", "core"], "collapsed": ["manufacturing"]},
            "instances": ["vanne.ttl"],
            "highlight": ["FunctionalSurface", "Alésage"],
            "depth": 2,
            "edges": {"mode": "list", "properties": ["has_part", "specified by"]},
            "sectors": [],
        }
    ]


def test_parse_views_applies_defaults_to_a_minimal_view() -> None:
    (view,) = parse_views([{"name": "Overview"}])

    assert view["type"] == "graph"
    assert view["modules"] == {"expanded": [], "collapsed": []}
    # No instance file named: the view shows the ontology on its own.
    assert view["instances"] == []
    assert view["highlight"] == []
    assert view["depth"] == 1
    assert view["edges"] == {"mode": "all", "properties": []}
    assert (view["committee"], view["piece"]) == ("", "")


@pytest.mark.parametrize("value", ["*", "all", "ALL"])
def test_parse_views_reads_a_wildcard_as_every_instance_file(value: str) -> None:
    (view,) = parse_views([{"name": "Everything", "instances": value}])

    assert view["instances"] is None


@pytest.mark.parametrize(
    ("name", "committee", "piece"),
    [
        ("Vanne · Conception", "Conception", "Vanne"),
        ("Métrologie · Bielle", "Métrologie", "Bielle"),
        ("Potence · Atelier", "Atelier", "Potence"),
        ("Vue d'ensemble", "", ""),
        ("a · b · c", "", ""),
    ],
)
def test_parse_views_guesses_committee_and_piece_from_the_name(
    name: str, committee: str, piece: str
) -> None:
    (view,) = parse_views([{"name": name}])

    assert (view["committee"], view["piece"]) == (committee, piece)


def test_parse_views_prefers_explicit_committee_and_piece() -> None:
    (view,) = parse_views(
        [{"name": "Vanne · Conception", "committee": "Fabrication", "piece": "Corps de vanne"}]
    )

    assert (view["committee"], view["piece"]) == ("Fabrication", "Corps de vanne")


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"scenarios": []}, "list of views"),
        ([{"type": "graph"}], 'View #1 needs a non-empty "name"'),
        ([{"name": "A"}, {"name": "A"}], "defined twice"),
        ([{"name": "A", "type": "pie"}], 'unknown type "pie"'),
        ([{"name": "A", "depth": 3}], '"depth" must be 0, 1 or 2'),
        ([{"name": "A", "depth": True}], '"depth" must be 0, 1 or 2'),
        ([{"name": "A", "edges": "some"}], '"edges" must be'),
        ([{"name": "A", "highlight": [1, 2]}], '"highlight" must be a list of names'),
        ([{"name": "A", "modules": {"folded": ["x"]}}], 'unknown key(s) in "modules": folded'),
        ([{"name": "A", "modules": ["design"]}], '"modules" must be an object'),
    ],
)
def test_parse_views_rejects_malformed_input(data: object, message: str) -> None:
    with pytest.raises(ViewsError) as excinfo:
        parse_views(data)

    assert message in str(excinfo.value)


def test_load_views_reads_a_file_and_reports_bad_json(tmp_path: Path) -> None:
    good = tmp_path / "views.json"
    # A UTF-8 BOM, as Windows editors like to add, must not break the load.
    good.write_bytes(b"\xef\xbb\xbf" + json.dumps({"views": [{"name": "Bielle · Métrologie"}]}).encode())
    bad = tmp_path / "broken.json"
    bad.write_text("{not json", encoding="utf-8")

    assert load_views(good)[0]["committee"] == "Métrologie"
    with pytest.raises(ViewsError, match="broken.json is not valid JSON"):
        load_views(bad)
    with pytest.raises(FileNotFoundError):
        load_views(tmp_path / "missing.json")


def test_check_views_lists_references_that_match_nothing() -> None:
    views = parse_views(
        [
            {
                "name": "Vanne · Conception",
                "type": "mandala",
                "modules": {"expanded": ["Design"], "collapsed": ["manufactoring"]},
                "instances": ["vanne", "bielle.ttl"],
                "highlight": ["functionalsurface", "Alesage"],
                "edges": ["HAS_PART", "touches"],
            },
            {"name": "Clean", "modules": {"collapsed": ["design"]}, "instances": "*"},
        ]
    )

    warnings = check_views(
        views,
        modules=["design", "manufacturing"],
        node_names=["FunctionalSurface", "Alésage"],
        instance_sources=["vanne.ttl"],
        properties=["has_part"],
        mandala_available=False,
    )

    assert warnings == [
        'View "Vanne · Conception": unknown module(s): manufactoring.',
        'View "Vanne · Conception": unknown instance file(s): bielle.ttl.',
        'View "Vanne · Conception": unknown class(es) or individual(s) to highlight: Alesage.',
        'View "Vanne · Conception": unknown relation(s): touches.',
        'View "Vanne · Conception": the mandala view is disabled, the graph view will be shown instead.',
    ]


ONTOLOGY_TTL = """
@prefix : <http://example.org/gdt#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<http://example.org/gdt> a owl:Ontology .
:Part a owl:Class ; rdfs:label "Part" .
:Feature a owl:Class ; rdfs:label "Feature" .
:has_feature a owl:ObjectProperty ; rdfs:label "has feature" ;
    rdfs:domain :Part ; rdfs:range :Feature .
"""

VALVE_TTL = """
@prefix : <http://example.org/gdt#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<http://example.org/valve#body> a owl:NamedIndividual, :Part ; rdfs:label "Corps de vanne" .
"""


def test_render_embeds_views_and_warns_about_unknown_references(tmp_path: Path) -> None:
    ontology_file = tmp_path / "gdt.ttl"
    ontology_file.write_text(ONTOLOGY_TTL, encoding="utf-8")
    valve_file = tmp_path / "vanne.ttl"
    valve_file.write_text(VALVE_TTL, encoding="utf-8")
    output_file = tmp_path / "graph.html"
    views = parse_views(
        [
            {
                "name": "Vanne · Conception",
                "type": "tree",
                "modules": {"collapsed": ["gdt"]},
                "instances": "vanne",
                "highlight": ["part", "Corps de vanne", "http://example.org/gdt#Feature"],
                "edges": ["has feature", "has_feature"],
            },
            {"name": "Typos", "highlight": ["Prat"], "edges": ["has_fature"]},
        ]
    )

    closure = load_ontology_closure(ontology_file, max_depth=0, rdf_format="turtle")
    render_interactive_graph(
        closure, output_file, instance_files=load_instance_files([valve_file]), views=views
    )
    html = output_file.read_text(encoding="utf-8")

    embedded = json.loads(re.search(r"const meetingData = (\{.*?\});\n", html).group(1))
    assert embedded["views"] == views
    assert "ontoviewerApplyView" in html
    # Only the second view has references that resolve to nothing.
    assert closure.errors == [
        'View "Typos": unknown class(es) or individual(s) to highlight: Prat.',
        'View "Typos": unknown relation(s): has_fature.',
    ]


def test_readme_views_example_is_a_valid_views_file() -> None:
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    block = re.search(r"```json\n(\{\s*\"views\".*?)\n```", readme, re.S)
    assert block, "the README no longer shows a views.json example"

    views = parse_views(json.loads(block.group(1)))

    # One view per digit key, and the three committees are recognised.
    assert len(views) == 9
    assert {view["committee"] for view in views} == {"Conception", "Fabrication", "Métrologie"}
    assert {view["type"] for view in views} == {"graph", "tree", "mandala"}
    assert {view["edges"]["mode"] for view in views} == {"all", "none", "bridges", "list"}
