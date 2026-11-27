from __future__ import annotations

import csv
import io
import json
from pathlib import Path
import re

import pytest

from ontoviewer.meeting import (
    CAPTURE_GRID_COLUMNS,
    annotation_id,
    annotation_id_prefix,
    capture_grid_csv,
    capture_grid_rows,
    capture_grid_vocabulary,
    d2_score,
    write_capture_grid,
)

ANNOTATIONS = [
    {
        "id": "C-01",
        "committee": "Conception",
        "piece": "Vanne",
        "element": "Alésage Ø20 H7",
        "classes": ["FeatureOfSize", "TolerancedFeature"],
        "status": "exprimable",
        "judgement": "ambigu",
        "type": "élément",
        "description": 'le diamètre ; "H7" n\'est pas porté\npar la spécification',
        "severity": "important",
    },
    {
        "id": "M-01",
        "committee": "Métrologie",
        "piece": "Bielle",
        "element": "Référence A — references → Face d'appui",
        "classes": "DatumPlane, FunctionalSurface",
        "status": "non",
        "judgement": "faux",
        "type": "pont",
        "description": "",
        "severity": "",
    },
]


def test_columns_are_exactly_the_capture_grid_ones_in_order() -> None:
    assert list(CAPTURE_GRID_COLUMNS) == [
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
        "Gommettes",
    ]


def test_vocabulary_keeps_statut_and_jugement_apart() -> None:
    vocabulary = capture_grid_vocabulary()

    assert vocabulary["statuses"] == ["exprimable", "en partie", "non"]
    assert vocabulary["judgements"] == ["juste", "ambigu", "faux"]
    assert vocabulary["types"] == ["élément", "vocabulaire", "pont", "règle"]
    assert vocabulary["severities"] == ["bloquant", "important", "confort"]
    assert vocabulary["delimiter"] == ";"
    assert vocabulary["columns"] == list(CAPTURE_GRID_COLUMNS)


@pytest.mark.parametrize(
    ("committee", "prefix"),
    [
        ("Conception", "C"),
        ("Fabrication", "F"),
        ("Métrologie", "M"),
        ("  métrologie", "M"),
        ("Évaluation", "E"),
        ("", "X"),
        ("3D", "X"),
    ],
)
def test_annotation_id_prefix_is_the_committee_initial(committee: str, prefix: str) -> None:
    assert annotation_id_prefix(committee) == prefix


def test_annotation_id_pads_the_sequence_number() -> None:
    assert annotation_id("Conception", 1) == "C-01"
    assert annotation_id("Métrologie", 12) == "M-12"
    assert annotation_id("Fabrication", 123) == "F-123"


def test_rows_follow_the_column_order_and_leave_gommettes_empty() -> None:
    rows = capture_grid_rows(ANNOTATIONS)

    assert rows[0] == [
        "C-01",
        "Conception",
        "Vanne",
        "Alésage Ø20 H7",
        "FeatureOfSize, TolerancedFeature",
        "exprimable",
        "ambigu",
        "élément",
        'le diamètre ; "H7" n\'est pas porté\npar la spécification',
        "important",
        "",
    ]
    # Classes given as text are passed through; missing optional fields are empty.
    assert rows[1][4] == "DatumPlane, FunctionalSurface"
    assert rows[1][8:] == ["", "", ""]
    assert all(len(row) == len(CAPTURE_GRID_COLUMNS) for row in rows)


def test_csv_uses_semicolons_crlf_and_quotes_only_what_needs_it() -> None:
    text = capture_grid_csv(ANNOTATIONS)
    lines = text.split("\r\n")

    assert lines[0] == "ID;Comité;Pièce;Élément;Classe(s) OntoGDT;Statut;Jugement;Type;Description;Gravité;Gommettes"
    assert lines[1].startswith("C-01;Conception;Vanne;Alésage Ø20 H7;FeatureOfSize, TolerancedFeature;exprimable;ambigu;élément;")
    # The comment holds a semicolon, quotes and a line break: quoted, quotes doubled.
    assert '"le diamètre ; ""H7"" n\'est pas porté\npar la spécification"' in text
    assert text.endswith(";pont;;;\r\n")

    # And it reads back to the same cells with a standard CSV reader.
    parsed = list(csv.reader(io.StringIO(text, newline=""), delimiter=";"))
    assert parsed[0] == list(CAPTURE_GRID_COLUMNS)
    assert parsed[1:] == capture_grid_rows(ANNOTATIONS)


def test_csv_of_no_annotation_is_just_the_header() -> None:
    assert capture_grid_csv([]) == ";".join(CAPTURE_GRID_COLUMNS) + "\r\n"


@pytest.mark.parametrize("comment", ["- manque le diamètre", "=SUM(A1)", "+1 pour ce terme", "@expert"])
def test_cells_that_look_like_formulas_are_neutralised(comment: str) -> None:
    (row,) = capture_grid_rows([{"id": "C-01", "description": comment}])

    assert row[8] == " " + comment


def test_write_capture_grid_adds_a_bom_for_excel(tmp_path: Path) -> None:
    target = tmp_path / "grille.csv"

    write_capture_grid(target, ANNOTATIONS)
    raw = target.read_bytes()

    assert raw.startswith(b"\xef\xbb\xbf")
    assert raw.count(b"\r\n") == 3
    assert b"\r\r\n" not in raw
    assert raw.decode("utf-8-sig") == capture_grid_csv(ANNOTATIONS)


@pytest.mark.parametrize(
    ("judgements", "score"),
    [
        ([], None),
        (["juste", "juste"], 5.0),
        (["faux"], 0.0),
        (["ambigu", "ambigu"], 2.5),
        (["juste", "ambigu", "faux"], 2.5),
        (["juste", "juste", "juste", "ambigu"], 4.375),
        # Anything that is not a judgement is ignored rather than counted as wrong.
        (["juste", "", "exprimable"], 5.0),
    ],
)
def test_d2_score(judgements: list[str], score: float | None) -> None:
    assert d2_score(judgements) == score


def test_rendered_page_carries_the_grid_vocabulary_and_a_storage_key(tmp_path: Path) -> None:
    pytest.importorskip("pyvis")
    from ontoviewer.loader import load_ontology_closure
    from ontoviewer.visualize import render_interactive_graph

    ontology_file = tmp_path / "gdt.ttl"
    ontology_file.write_text(
        """
@prefix : <http://example.org/gdt#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
<http://example.org/gdt> a owl:Ontology .
:Part a owl:Class .
""",
        encoding="utf-8",
    )
    output_file = tmp_path / "graph.html"
    closure = load_ontology_closure(ontology_file, max_depth=0, rdf_format="turtle")
    render_interactive_graph(closure, output_file)
    html = output_file.read_text(encoding="utf-8")
    data = json.loads(re.search(r"const meetingData = (\{.*?\});\n", html).group(1))

    assert data["captureGrid"] == capture_grid_vocabulary()
    assert data["storageKey"] == "http://example.org/gdt"
    # Storage is always guarded, and the export is wired to the page.
    assert "ontoviewerExportAnnotations" in html
    script = html[html.index("function meetingLoadAnnotations") : html.index("function meetingContext")]
    assert script.count("try {") == 2 and script.count("catch (error)") == 2
    assert script.count("localStorage") == 2
