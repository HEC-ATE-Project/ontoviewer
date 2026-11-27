from __future__ import annotations

from io import BytesIO
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("flask")

from ontoviewer.webapp import create_app


def test_render_uses_redirect_and_current_render_state(tmp_path: Path, monkeypatch) -> None:
    recorded_kwargs = {}

    def fake_load_ontology_closure(*args, **kwargs):
        recorded_kwargs.update(kwargs)
        return SimpleNamespace(errors=[])

    def fake_render_interactive_graph(
        _closure, output_path: Path, *, label_mode: str, include_mandala: bool = True, **_extra
    ):
        recorded_kwargs["include_mandala"] = include_mandala
        output_path.write_text("<html><body>graph</body></html>", encoding="utf-8")
        return {
            "ontologies": 1,
            "ontology_refs": 1,
            "classes": 2,
            "individuals": 0,
            "relations": 1,
            "imports": 0,
            "unresolved_imports": 0,
        }

    monkeypatch.setattr("ontoviewer.webapp.load_ontology_closure", fake_load_ontology_closure)
    monkeypatch.setattr("ontoviewer.webapp.render_interactive_graph", fake_render_interactive_graph)

    app = create_app(storage_dir=tmp_path / "storage")
    client = app.test_client()

    response = client.post(
        "/render",
        data={
            "ontology_file": (BytesIO(b"@prefix owl: <http://www.w3.org/2002/07/owl#> ."), "demo.ttl"),
            "max_depth": "2",
            "rdf_format": "turtle",
            "label_mode": "human",
            "allow_insecure_ssl": "1",
        },
        content_type="multipart/form-data",
        follow_redirects=False,
    )

    assert response.status_code == 302
    location = response.headers["Location"]
    assert location.startswith("/?render_id=")

    home = client.get(location)
    page = home.get_data(as_text=True)
    assert "Current render:" in page
    assert "demo.ttl" in page
    assert "Choose a new file if you want to replace it." in page
    assert "insecure fallback enabled" in page
    assert 'id="ontoviewer-theme-toggle"' in page
    assert 'id="ontoviewer-graph-frame"' in page
    assert 'ontoviewer-theme' in page
    assert recorded_kwargs["allow_insecure_ssl"] is True
    # The form above omits the mandala checkbox, so it must render without it.
    assert recorded_kwargs["include_mandala"] is False


def test_missing_render_id_shows_error(tmp_path: Path) -> None:
    app = create_app(storage_dir=tmp_path / "storage")
    client = app.test_client()

    response = client.get("/?render_id=does-not-exist")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "The requested render is no longer available." in page


def test_render_passes_uploaded_instance_files_to_the_renderer(tmp_path: Path, monkeypatch) -> None:
    recorded = {}

    def fake_render_interactive_graph(_closure, output_path: Path, **kwargs):
        recorded["instances"] = [
            (item.name, len(item.graph)) for item in kwargs.get("instance_files", [])
        ]
        output_path.write_text("<html><body>graph</body></html>", encoding="utf-8")
        return {
            "ontologies": 1,
            "ontology_refs": 1,
            "classes": 1,
            "individuals": 1,
            "relations": 0,
            "imports": 0,
            "unresolved_imports": 0,
        }

    monkeypatch.setattr(
        "ontoviewer.webapp.load_ontology_closure", lambda *a, **k: SimpleNamespace(errors=[])
    )
    monkeypatch.setattr("ontoviewer.webapp.render_interactive_graph", fake_render_interactive_graph)

    client = create_app(storage_dir=tmp_path / "storage").test_client()
    instance_ttl = b"<http://example.org/p#valve> a <http://example.org/o#Part> ."
    response = client.post(
        "/render",
        data={
            "ontology_file": (BytesIO(b"@prefix ex: <http://example.org/> ."), "onto.ttl"),
            "instance_files": [(BytesIO(instance_ttl), "valve.ttl"), (BytesIO(instance_ttl), "rod.ttl")],
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 302
    assert recorded["instances"] == [("valve.ttl", 1), ("rod.ttl", 1)]
    page = client.get(response.headers["Location"]).get_data(as_text=True)
    assert "valve.ttl, rod.ttl" in page


def test_render_reads_an_uploaded_views_file(tmp_path: Path, monkeypatch) -> None:
    recorded = {}

    def fake_render_interactive_graph(_closure, output_path: Path, **kwargs):
        recorded["views"] = kwargs.get("views")
        output_path.write_text("<html><body>graph</body></html>", encoding="utf-8")
        return {
            "ontologies": 1,
            "ontology_refs": 1,
            "classes": 1,
            "individuals": 0,
            "relations": 0,
            "imports": 0,
            "unresolved_imports": 0,
        }

    monkeypatch.setattr(
        "ontoviewer.webapp.load_ontology_closure", lambda *a, **k: SimpleNamespace(errors=[])
    )
    monkeypatch.setattr("ontoviewer.webapp.render_interactive_graph", fake_render_interactive_graph)
    client = create_app(storage_dir=tmp_path / "storage").test_client()

    def post(views_json: bytes):
        return client.post(
            "/render",
            data={
                "ontology_file": (BytesIO(b"@prefix ex: <http://example.org/> ."), "onto.ttl"),
                "views_file": (BytesIO(views_json), "views.json"),
            },
            content_type="multipart/form-data",
        )

    response = post(b'{"views": [{"name": "Bielle \xc2\xb7 Fabrication", "type": "tree"}]}')
    assert response.status_code == 302
    assert [view["name"] for view in recorded["views"]] == ["Bielle \u00b7 Fabrication"]
    assert recorded["views"][0]["committee"] == "Fabrication"
    assert "Bielle" in client.get(response.headers["Location"]).get_data(as_text=True)

    # A broken file is reported on the form instead of producing a render.
    response = post(b'[{"name": "A", "depth": 9}]')
    assert response.status_code == 200
    assert "depth" in response.get_data(as_text=True)


def test_render_passes_the_meeting_mode_checkbox(tmp_path: Path, monkeypatch) -> None:
    recorded = []

    def fake_render_interactive_graph(_closure, output_path: Path, **kwargs):
        recorded.append(kwargs.get("meeting_mode"))
        output_path.write_text("<html><body>graph</body></html>", encoding="utf-8")
        return {
            "ontologies": 1,
            "ontology_refs": 1,
            "classes": 1,
            "individuals": 0,
            "relations": 0,
            "imports": 0,
            "unresolved_imports": 0,
        }

    monkeypatch.setattr(
        "ontoviewer.webapp.load_ontology_closure", lambda *a, **k: SimpleNamespace(errors=[])
    )
    monkeypatch.setattr("ontoviewer.webapp.render_interactive_graph", fake_render_interactive_graph)
    client = create_app(storage_dir=tmp_path / "storage").test_client()

    for extra in ({}, {"meeting_mode": "1"}):
        response = client.post(
            "/render",
            data={"ontology_file": (BytesIO(b"@prefix ex: <http://example.org/> ."), "onto.ttl"), **extra},
            content_type="multipart/form-data",
        )
        assert response.status_code == 302

    assert recorded == [False, True]
    # The form remembers the choice of the render being shown.
    page = client.get(response.headers["Location"]).get_data(as_text=True)
    assert re.search(r'name="meeting_mode"[^>]*checked', page, re.S)
    assert "allowfullscreen" in page


def test_render_reads_an_uploaded_missing_classes_file(tmp_path: Path, monkeypatch) -> None:
    recorded = {}

    def fake_render_interactive_graph(_closure, output_path: Path, **kwargs):
        recorded["missing"] = [(item.name, item.module, item.parent) for item in kwargs["missing_classes"]]
        output_path.write_text("<html><body>graph</body></html>", encoding="utf-8")
        return {
            "ontologies": 1,
            "ontology_refs": 1,
            "classes": 1,
            "individuals": 0,
            "relations": 0,
            "imports": 0,
            "unresolved_imports": 0,
        }

    monkeypatch.setattr(
        "ontoviewer.webapp.load_ontology_closure", lambda *a, **k: SimpleNamespace(errors=[])
    )
    monkeypatch.setattr("ontoviewer.webapp.render_interactive_graph", fake_render_interactive_graph)
    client = create_app(storage_dir=tmp_path / "storage").test_client()

    response = client.post(
        "/render",
        data={
            "ontology_file": (BytesIO(b"@prefix ex: <http://example.org/> ."), "onto.ttl"),
            "missing_file": (BytesIO("nom;module;parent\nThread;design;Feature\n".encode()), "manques.csv"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 302
    assert recorded["missing"] == [("Thread", "design", "Feature")]
