from __future__ import annotations

from html import unescape
import json
from pathlib import Path
import re

import pytest

pytest.importorskip("pyvis")
pytest.importorskip("typer")

from typer.testing import CliRunner

from ontoviewer import cli
from ontoviewer.loader import load_ontology_closure
from ontoviewer.meeting_script import UI_FRENCH, UI_FRENCH_PREFIXES
from ontoviewer.visualize import render_interactive_graph

ONTOLOGY_TTL = """
@prefix : <http://example.org/gdt#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<http://example.org/gdt> a owl:Ontology ; owl:imports <http://example.org/unresolved> .
:Part a owl:Class .
:bolt a owl:NamedIndividual, :Part .
"""


def _render(tmp_path: Path, **kwargs) -> str:
    ontology_file = tmp_path / "gdt.ttl"
    ontology_file.write_text(ONTOLOGY_TTL, encoding="utf-8")
    output_file = tmp_path / "graph.html"
    closure = load_ontology_closure(ontology_file, max_depth=0, rdf_format="turtle")
    render_interactive_graph(closure, output_file, **kwargs)
    return output_file.read_text(encoding="utf-8")


def _meeting_data(html: str) -> dict:
    return json.loads(re.search(r"const meetingData = (\{.*?\});\n", html).group(1))


def test_meeting_mode_is_off_by_default_and_on_when_requested(tmp_path: Path) -> None:
    assert _meeting_data(_render(tmp_path))["meeting"] is False

    html = _render(tmp_path, meeting_mode=True)
    assert _meeting_data(html)["meeting"] is True
    # The in-page toggle exists either way.
    assert 'id="ontoviewer-meeting-toggle"' in html
    assert "ontoviewerToggleMeeting()" in html


def test_every_french_entry_translates_text_that_is_really_in_the_page(tmp_path: Path) -> None:
    # The French table is keyed by the English wording. If a label is reworded
    # in the page and not in the table, meeting mode silently stays in English.
    html = _render(tmp_path)
    # Leave out the embedded table itself, or every key would trivially match.
    html = re.sub(r"const meetingData = \{.*?\};\n", "", html, count=1)
    page = re.sub(r"\s+", " ", unescape(html))
    # Only written when a render has no ontology at all, which cannot be loaded.
    conditional = {"No loaded ontologies"}

    missing = [english for english in UI_FRENCH if english not in page and english not in conditional]
    assert missing == []
    for english_prefix, _french_prefix in UI_FRENCH_PREFIXES:
        assert english_prefix in page


def test_french_table_is_embedded_for_the_browser(tmp_path: Path) -> None:
    data = _meeting_data(_render(tmp_path))

    assert data["frenchUi"]["Family tree view"] == "Vue arbre"
    assert data["frenchUi"] == UI_FRENCH
    assert data["frenchUiPrefixes"] == [list(pair) for pair in UI_FRENCH_PREFIXES]
    # No entry maps a text to itself, and no two English texts share a French
    # one: leaving meeting mode translates back through the reversed table.
    assert all(english != french for english, french in UI_FRENCH.items())
    assert len(set(UI_FRENCH.values())) == len(UI_FRENCH)


def test_cli_meeting_flag_reaches_the_page(tmp_path: Path) -> None:
    ontology = tmp_path / "onto.ttl"
    ontology.write_text(ONTOLOGY_TTL, encoding="utf-8")
    output = tmp_path / "out.html"

    result = CliRunner().invoke(
        cli.app,
        ["render", str(ontology), "--no-check-updates", "-d", "0", "--meeting", "-o", str(output)],
    )

    assert result.exit_code == 0, result.output
    assert _meeting_data(output.read_text(encoding="utf-8"))["meeting"] is True


def test_page_offers_png_and_svg_export_named_after_the_view(tmp_path: Path) -> None:
    html = _render(tmp_path)

    assert "ontoviewerExportPng()" in html
    assert "ontoviewerExportSvg()" in html
    # The file name is built from the current view's name and the view type.
    export_name = html[html.index("function meetingExportBaseName") : html.index("function meetingBackgroundColor")]
    assert "meetingFileSlug(view.name)" in export_name
    assert 'mandala: "mandala"' in export_name
    # SVG is a 2D export: the mandala view is refused rather than drawn wrong.
    export_svg = html[html.index("function meetingExportSvg") : html.index("function meetingExportPanelHtml")]
    assert 'viewMode === "mandala"' in export_svg
