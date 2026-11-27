"""Browser-side layer for expert-committee sessions.

``MEETING_SCRIPT`` is spliced verbatim into the controls IIFE built by
:mod:`ontoviewer.visualize`, right after the mandala renderer, so it closes over
that IIFE's state (``network``, ``viewMode``, ``themeMode``, ``labelMode``,
``meetingData`` ...) and its helpers (``applyLabelMode``, ``applyViewMode`` ...).

It is a plain string rather than part of the controls f-string for the same
reason the mandala script is: JavaScript braces would all have to be doubled.

The existing code calls into this layer at four points, and nowhere else:

* ``meetingExtraHiddenNodeIds()`` from ``hiddenClassIds``;
* ``meetingAdjustEdge(edge, next)`` from ``refreshEdgeVisibility``;
* ``meetingDecorateNodes()`` after ``applyNodeStyle`` / ``refreshSearchHighlight``;
* ``meetingInit()`` once everything else is set up.
"""

from __future__ import annotations

MEETING_STYLE = """
<style>
.ontoviewer-meeting-check {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 3px 0;
  font-size: 12px;
  color: var(--ov-text);
  cursor: pointer;
}
.ontoviewer-meeting-check input {
  margin: 0;
  flex: none;
}
.ontoviewer-meeting-count {
  margin-left: auto;
  color: var(--ov-text-soft);
  font-size: 11px;
}
.ontoviewer-node-diamond {
  display: inline-block;
  width: 11px;
  height: 11px;
  margin: 0 3px;
  transform: rotate(45deg);
  background: #fde68a;
  border: 2px solid #64748b;
  vertical-align: middle;
}
.ontoviewer-line-instance-type {
  border-top-color: #a855f7 !important;
  border-top-style: dotted !important;
}
.ontoviewer-line-instance-relation {
  border-top-color: #0d9488 !important;
}
</style>
"""

MEETING_SCRIPT = r"""
  // ==== Meeting layer ======================================================
  let meetingMode = false;

  // ---- Instances ----------------------------------------------------------
  // Each individual lists the files it came from ("" = the ontology itself).
  // A source can be switched off; an individual stays visible as long as one
  // of its sources is on.
  const meetingSourcesByIndividual = {};
  const meetingSourceCounts = {};
  const meetingHiddenSources = new Set();
  network.body.data.nodes.forEach((node) => {
    if (!node.isIndividualNode) { return; }
    const sources = Array.isArray(node.instanceSources) && node.instanceSources.length > 0
      ? node.instanceSources : [""];
    meetingSourcesByIndividual[node.id] = sources;
    sources.forEach((source) => {
      meetingSourceCounts[source] = (meetingSourceCounts[source] || 0) + 1;
    });
  });
  (mandalaData.individuals || []).forEach((ind) => {
    if (!meetingSourcesByIndividual[ind.id]) {
      meetingSourcesByIndividual[ind.id] = (ind.sources && ind.sources.length > 0) ? ind.sources : [""];
    }
  });

  function meetingText(en, fr) {
    return meetingMode ? fr : en;
  }

  function meetingEscape(text) {
    return String(text === undefined || text === null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function meetingSourceNames() {
    const declared = Array.isArray(meetingData.instanceSources) ? meetingData.instanceSources.slice() : [];
    Object.keys(meetingSourceCounts).sort().forEach((source) => {
      if (declared.indexOf(source) < 0) { declared.push(source); }
    });
    return declared;
  }

  function meetingIndividualVisible(nodeId) {
    const sources = meetingSourcesByIndividual[nodeId];
    if (!sources) { return true; }
    return sources.some((source) => !meetingHiddenSources.has(source));
  }

  // Nodes the meeting layer hides on top of the regular fold/collapse rules.
  function meetingExtraHiddenNodeIds() {
    const hidden = [];
    if (meetingHiddenSources.size === 0) { return hidden; }
    Object.keys(meetingSourcesByIndividual).forEach((nodeId) => {
      if (!meetingIndividualVisible(nodeId)) { hidden.push(nodeId); }
    });
    return hidden;
  }

  // Last word on an edge's visibility, colour and font. `next` holds what the
  // regular rules decided; return it, modified or not.
  function meetingAdjustEdge(edge, next) {
    if (edge.edgeType === "instance-type" && viewMode === "tree" && edge.treePrimaryType) {
      // The family tree already draws this link as a parent connector.
      next.hidden = true;
    }
    return next;
  }

  // Restyle the nodes the regular styling treats as plain classes.
  function meetingDecorateNodes() {
    const nodesDs = network.body.data.nodes;
    const updates = [];
    const extraHidden = new Set(meetingExtraHiddenNodeIds());
    const activeSearchId = currentSearchNodeId();
    nodesDs.forEach((node) => {
      if (!node.isIndividualNode) { return; }
      const emphasis = node.id === activeSearchId ? 2 : 0;
      const update = { id: node.id };
      if (viewMode === "tree") {
        update.shape = "box";
        update.shapeProperties = { borderRadius: 16, borderDashes: false };
        update.borderWidth = 2.5 + emphasis;
        // The fill is a fixed pale amber, so the label stays dark in both themes.
        update.font = { color: "#111827", strokeWidth: 0 };
      } else {
        update.shape = "diamond";
        update.size = 12;
        update.borderWidth = 2 + emphasis;
      }
      if (extraHidden.has(node.id)) {
        update.hidden = true;
        update.physics = false;
      }
      updates.push(update);
    });
    if (updates.length > 0) {
      nodesDs.update(updates);
    }
  }

  // Re-run the regular visibility pipeline after a meeting-layer change.
  function meetingRefreshGraph() {
    applyLabelMode(labelMode);
    if (mandalaEnabled) {
      rebuildMandalaIfActive();
    }
    if (viewMode !== "mandala") {
      network.redraw();
    }
  }

  function meetingInstancesPanelHtml() {
    const sources = meetingSourceNames();
    if (sources.length === 0) { return ""; }
    const rows = sources.map((source) => {
      const label = source === "" ? meetingText("(in the ontology)", "(dans l'ontologie)") : source;
      const checked = meetingHiddenSources.has(source) ? "" : " checked";
      return "<label class=\"ontoviewer-meeting-check\">"
        + "<input type=\"checkbox\"" + checked
        + " onchange=\"window.ontoviewerSetInstanceSource('" + encodeURIComponent(source) + "', this.checked)\" />"
        + "<span>" + meetingEscape(label) + "</span>"
        + "<span class=\"ontoviewer-meeting-count\">" + (meetingSourceCounts[source] || 0) + "</span>"
        + "</label>";
    }).join("");
    return "<hr />"
      + "<div class=\"ontoviewer-legend-title\">" + meetingText("Instances", "Instances") + "</div>"
      + rows
      + "<div class=\"ontoviewer-legend-row\"><span class=\"ontoviewer-node-diamond\"></span> "
      + meetingText("Individual (diamond in graph view, rounded box in family-tree view)",
                    "Individu (losange en vue graphe, boîte arrondie en vue arbre)") + "</div>"
      + "<div class=\"ontoviewer-legend-row\"><span class=\"ontoviewer-line ontoviewer-line-instance-type\"></span> "
      + meetingText("rdf:type edge (individual to its class)", "arête rdf:type (individu vers sa classe)") + "</div>"
      + "<div class=\"ontoviewer-legend-row\"><span class=\"ontoviewer-line ontoviewer-line-instance-relation\"></span> "
      + meetingText("relation between individuals", "relation entre individus") + "</div>";
  }

  function meetingRenderPanel() {
    const panel = document.getElementById("ontoviewer-meeting-panel");
    if (!panel) { return; }
    panel.innerHTML = meetingInstancesPanelHtml();
  }

  function meetingSetInstanceSource(source, visible) {
    if (visible) { meetingHiddenSources.delete(source); } else { meetingHiddenSources.add(source); }
    meetingRefreshGraph();
    meetingRenderPanel();
  }

  window.ontoviewerSetInstanceSource = function(encodedSource, visible) {
    meetingSetInstanceSource(decodeURIComponent(encodedSource), Boolean(visible));
  };

  function meetingInit() {
    meetingRenderPanel();
  }
"""
