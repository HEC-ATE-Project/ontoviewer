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
* ``meetingDecorateMandala(state)`` after each mandala rebuild;
* ``meetingToggleFocusSeed(nodeId)`` on shift-click;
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
.ontoviewer-meeting-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin: 4px 0;
  font-size: 12px;
  color: var(--ov-text);
}
.ontoviewer-meeting-list {
  max-height: 220px;
  overflow: auto;
  margin: 4px 0;
  padding: 4px 6px;
  border: 1px solid var(--ov-border);
  border-radius: 6px;
}
.ontoviewer-meeting-details > summary {
  cursor: pointer;
  font-size: 12px;
  font-weight: 600;
  color: var(--ov-text);
  margin: 4px 0;
}
.ontoviewer-meeting-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin: 2px 4px 2px 0;
  padding: 2px 4px 2px 8px;
  border: 1px solid var(--ov-border-strong);
  border-radius: 999px;
  font-size: 12px;
  color: var(--ov-text);
}
.ontoviewer-controls .ontoviewer-meeting-chip button {
  margin: 0;
  padding: 0 5px;
  border: 0;
  background: transparent;
  cursor: pointer;
}
.ontoviewer-controls button.ontoviewer-meeting-on {
  background: var(--ov-button-bg-active);
  border-color: #2563eb;
  font-weight: 600;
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

  // ---- Highlight ----------------------------------------------------------
  // Seeds plus their neighbourhood up to `meetingFocusDepth` hops stay lit;
  // everything else is dimmed, never hidden.
  const meetingFocusSeeds = [];
  let meetingFocusDepth = 1;
  let meetingLitNodeIds = null;
  const meetingNeighbours = {};
  const MEETING_SEMANTIC_EDGE_TYPES = ["subclass", "property", "instance-type", "instance-property"];

  // ---- Edge filters -------------------------------------------------------
  // Relations are filtered by property; a property's key is its raw label.
  const meetingProperties = {};
  const meetingHiddenProperties = new Set();
  let meetingBridgesOnly = false;
  let meetingBridgeCount = 0;
  let meetingRelationsListOpen = false;

  network.body.data.edges.forEach((edge) => {
    if (edge.treeOnly || MEETING_SEMANTIC_EDGE_TYPES.indexOf(edge.edgeType) < 0) { return; }
    const from = edge.semanticFrom || edge.from;
    const to = edge.semanticTo || edge.to;
    if (!meetingNeighbours[from]) { meetingNeighbours[from] = []; }
    if (!meetingNeighbours[to]) { meetingNeighbours[to] = []; }
    meetingNeighbours[from].push(to);
    meetingNeighbours[to].push(from);
    if (edge.edgeType === "property" || edge.edgeType === "instance-property") {
      const key = edge.rawLabel || edge.humanLabel || "";
      if (!meetingProperties[key]) {
        meetingProperties[key] = { key: key, label: edge.humanLabel || key, count: 0 };
      }
      meetingProperties[key].count += 1;
      if (edge.isBridge) { meetingBridgeCount += 1; }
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

  // "relation" = a property link, "hierarchy" = subclass / rdf:type,
  // "structure" = the family tree's own connectors, "other" = everything else.
  function meetingEdgeKind(edge) {
    if (edge.treeOnly) {
      return edge.treeSemanticType === "property" ? "relation" : "structure";
    }
    if (edge.edgeType === "property" || edge.edgeType === "instance-property") { return "relation"; }
    if (edge.edgeType === "subclass" || edge.edgeType === "instance-type") { return "hierarchy"; }
    return "other";
  }

  function meetingEdgeIsLit(edge, lit) {
    if (edge.treeOnly && !(edge.semanticFrom && edge.semanticTo)) {
      const targets = Array.isArray(edge.treeHighlightTargets) ? edge.treeHighlightTargets : [];
      return targets.some((target) => lit.has(target));
    }
    return lit.has(edge.semanticFrom || edge.from) && lit.has(edge.semanticTo || edge.to);
  }

  function meetingFade(color, alpha) {
    const hex = /^#([0-9a-f]{6})$/i.exec(color || "");
    if (!hex) { return "rgba(148, 163, 184, " + alpha + ")"; }
    const value = parseInt(hex[1], 16);
    return "rgba(" + ((value >> 16) & 255) + ", " + ((value >> 8) & 255) + ", " + (value & 255) + ", " + alpha + ")";
  }

  // Last word on an edge's visibility, colour and font. `next` holds what the
  // regular rules decided; return it, modified or not.
  function meetingAdjustEdge(edge, next) {
    const kind = meetingEdgeKind(edge);
    if (edge.edgeType === "instance-type" && viewMode === "tree" && edge.treePrimaryType) {
      // The family tree already draws this link as a parent connector.
      next.hidden = true;
    }
    if (kind === "relation") {
      const key = edge.treeOnly ? edge.treePropertyKey : (edge.rawLabel || edge.humanLabel || "");
      if (meetingHiddenProperties.has(key)) { next.hidden = true; }
    }
    if (meetingBridgesOnly && (kind === "hierarchy" || (kind === "relation" && !edge.isBridge))) {
      next.hidden = true;
    }
    if (!next.hidden && meetingLitNodeIds !== null && !meetingEdgeIsLit(edge, meetingLitNodeIds)) {
      next.color = { color: next.color, opacity: 0.06 };
      if (next.font) {
        // A dimmed edge keeps its line but drops its label: hundreds of faint
        // labels would still read as noise around the highlighted nodes.
        next.font = Object.assign({}, next.font, { color: "rgba(0, 0, 0, 0)", strokeWidth: 0 });
      }
    }
    return next;
  }

  function meetingRecomputeLit() {
    const seeds = meetingFocusSeeds.filter((id) => network.body.data.nodes.get(id));
    if (seeds.length === 0) {
      meetingLitNodeIds = null;
      return;
    }
    const lit = new Set(seeds);
    let frontier = seeds.slice();
    for (let hop = 0; hop < meetingFocusDepth; hop++) {
      const next = [];
      frontier.forEach((id) => {
        (meetingNeighbours[id] || []).forEach((neighbour) => {
          if (!lit.has(neighbour)) { lit.add(neighbour); next.push(neighbour); }
        });
      });
      frontier = next;
    }
    meetingLitNodeIds = lit;
  }

  function meetingNodeFont(node, dimmed) {
    const tree = viewMode === "tree";
    const size = Math.round(14 * (meetingMode ? (tree ? 1.15 : 1.6) : 1));
    let color = themeFontColor();
    let strokeWidth = 0;
    if (node.isIndividualNode && tree) {
      // The fill is a fixed pale amber, so the label stays dark in both themes.
      color = "#111827";
    } else if (node.isOntologyNode && !node.ontologyLoaded) {
      color = themeMutedFontColor();
    } else if (node.isClassNode && !tree) {
      strokeWidth = 4;
    }
    if (dimmed) {
      return { size: size, color: meetingFade(color, 0.18), strokeWidth: 0 };
    }
    return { size: size, color: color, strokeWidth: strokeWidth, strokeColor: themeStrokeColor() };
  }

  // Final styling pass over the nodes: individuals get their own look, and
  // every node gets its dimming and font. Runs after the regular styling.
  function meetingDecorateNodes() {
    const nodesDs = network.body.data.nodes;
    const updates = [];
    const extraHidden = new Set(meetingExtraHiddenNodeIds());
    const activeSearchId = currentSearchNodeId();
    const lit = meetingLitNodeIds;
    const tree = viewMode === "tree";
    const graphScale = meetingMode ? 1.5 : 1;
    const litGroups = new Set();
    if (lit !== null) {
      lit.forEach((id) => {
        const litNode = nodesDs.get(id);
        if (litNode && litNode.ontologyGroup) { litGroups.add(litNode.ontologyGroup); }
      });
    }
    nodesDs.forEach((node) => {
      if (node.isTreeHelperNode || !(node.isClassNode || node.isOntologyNode || node.ontologyCluster)) {
        return;
      }
      const isActiveSearch = node.id === activeSearchId;
      let dimmed = false;
      if (lit !== null && !isActiveSearch) {
        dimmed = node.ontologyCluster ? !litGroups.has(node.ontologyGroup) : !lit.has(node.id);
      }
      const update = { id: node.id, opacity: dimmed ? 0.16 : 1, font: meetingNodeFont(node, dimmed) };
      const emphasis = isActiveSearch ? 2 : 0;
      if (node.isIndividualNode) {
        if (tree) {
          update.shape = "box";
          update.shapeProperties = { borderRadius: 16, borderDashes: false };
          update.borderWidth = 2.5 + emphasis;
        } else {
          update.shape = "diamond";
          update.size = 12 * graphScale;
          update.borderWidth = 2 + emphasis;
        }
        if (extraHidden.has(node.id)) {
          update.hidden = true;
          update.physics = false;
        }
      } else if (node.isClassNode && !tree) {
        update.size = 16 * graphScale;
      }
      updates.push(update);
    });
    if (updates.length > 0) {
      nodesDs.update(updates);
    }
  }

  // Same dimming in the 3D view, applied to the freshly built meshes.
  function meetingDecorateMandala(state) {
    const lit = meetingLitNodeIds;
    state.contentGroup.children.forEach((object) => {
      const data = object.userData || {};
      if (!object.material) { return; }
      if (data.node) {
        const dimmed = lit !== null && !lit.has(data.node.id);
        object.material.transparent = dimmed;
        object.material.opacity = dimmed ? 0.1 : 1;
        object.material.depthWrite = !dimmed;
      } else if (data.edge) {
        if (data.baseOpacity === undefined) { data.baseOpacity = object.material.opacity; }
        const edgeLit = lit === null || (lit.has(data.edge.from) && lit.has(data.edge.to));
        object.material.opacity = edgeLit ? data.baseOpacity : 0.04;
      }
    });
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

  function meetingNodeLabel(nodeId) {
    const node = network.body.data.nodes.get(nodeId);
    if (!node) { return nodeId; }
    return (labelMode === "human" ? (node.humanLabel || node.rawLabel) : (node.rawLabel || node.humanLabel))
      || String(node.label || nodeId).replace(/\n/g, " ");
  }

  function meetingFitToLit() {
    if (viewMode === "mandala") { return; }
    const ids = [];
    if (meetingLitNodeIds !== null) {
      meetingLitNodeIds.forEach((id) => {
        const node = network.body.data.nodes.get(id);
        if (node && !node.hidden && !collapsedOntologyGroups.has(node.ontologyGroup)) { ids.push(id); }
      });
    }
    const animation = { duration: 450, easingFunction: "easeInOutQuad" };
    if (ids.length > 0) {
      network.fit({ nodes: ids, animation: animation });
    } else {
      network.fit({ animation: animation });
    }
  }

  function meetingFocusChanged(fit) {
    meetingRecomputeLit();
    meetingRefreshGraph();
    meetingRenderPanel();
    if (fit) { meetingFitToLit(); }
  }

  function meetingToggleFocusSeed(nodeId) {
    const node = network.body.data.nodes.get(nodeId);
    if (!node || !node.isClassNode) { return; }
    const index = meetingFocusSeeds.indexOf(nodeId);
    if (index >= 0) { meetingFocusSeeds.splice(index, 1); } else { meetingFocusSeeds.push(nodeId); }
    meetingFocusChanged(false);
  }

  function meetingSetFocus(nodeIds, depth, fit) {
    meetingFocusSeeds.length = 0;
    (nodeIds || []).forEach((id) => {
      if (meetingFocusSeeds.indexOf(id) < 0) { meetingFocusSeeds.push(id); }
    });
    if (depth === 0 || depth === 1 || depth === 2) { meetingFocusDepth = depth; }
    meetingFocusChanged(fit);
  }

  function meetingHighlightPanelHtml() {
    const chips = meetingFocusSeeds.map((id) => {
      return "<span class=\"ontoviewer-meeting-chip\">" + meetingEscape(meetingNodeLabel(id))
        + "<button type=\"button\" title=\"" + meetingText("Remove", "Retirer") + "\""
        + " onclick=\"window.ontoviewerRemoveFocusSeed('" + encodeURIComponent(id) + "')\">&times;</button></span>";
    }).join("");
    const depthButtons = [0, 1, 2].map((depth) => {
      const on = depth === meetingFocusDepth ? " class=\"ontoviewer-meeting-on\"" : "";
      return "<button type=\"button\"" + on + " onclick=\"window.ontoviewerSetFocusDepth(" + depth + ")\">" + depth + "</button>";
    }).join("");
    return "<hr />"
      + "<div class=\"ontoviewer-legend-title\">" + meetingText("Highlight", "Mise en évidence") + "</div>"
      + (chips || "<div class=\"ontoviewer-legend-hint\">"
          + meetingText("Shift-click a node to highlight it; the rest is dimmed.",
                        "Maj-clic sur un nœud pour le mettre en évidence ; le reste est atténué.") + "</div>")
      + "<div class=\"ontoviewer-meeting-row\"><span>" + meetingText("Neighbourhood (hops)", "Voisinage (sauts)") + "</span>"
      + depthButtons + "</div>"
      + "<div class=\"ontoviewer-meeting-row\">"
      + "<button type=\"button\" onclick=\"window.ontoviewerFocusSearchResult()\">"
      + meetingText("Highlight search result", "Mettre en évidence le résultat") + "</button>"
      + "<button type=\"button\" onclick=\"window.ontoviewerClearFocus()\""
      + (meetingFocusSeeds.length === 0 ? " disabled" : "") + ">"
      + meetingText("Clear highlight", "Effacer") + "</button></div>";
  }

  function meetingRelationsPanelHtml() {
    const keys = Object.keys(meetingProperties).sort((a, b) => {
      const la = meetingProperties[a].label.toLowerCase();
      const lb = meetingProperties[b].label.toLowerCase();
      return la < lb ? -1 : (la > lb ? 1 : 0);
    });
    if (keys.length === 0) { return ""; }
    const rows = keys.map((key) => {
      const property = meetingProperties[key];
      const checked = meetingHiddenProperties.has(key) ? "" : " checked";
      return "<label class=\"ontoviewer-meeting-check\" title=\"" + meetingEscape(key) + "\">"
        + "<input type=\"checkbox\"" + checked
        + " onchange=\"window.ontoviewerSetPropertyVisible('" + encodeURIComponent(key) + "', this.checked)\" />"
        + "<span>" + meetingEscape(property.label) + "</span>"
        + "<span class=\"ontoviewer-meeting-count\">" + property.count + "</span></label>";
    }).join("");
    const shown = keys.length - meetingHiddenProperties.size;
    return "<hr />"
      + "<div class=\"ontoviewer-legend-title\">" + meetingText("Relation edges", "Arêtes de relation") + "</div>"
      + "<div class=\"ontoviewer-meeting-row\">"
      + "<button type=\"button\" id=\"ontoviewer-bridges-toggle\"" + (meetingBridgesOnly ? " class=\"ontoviewer-meeting-on\"" : "")
      + " onclick=\"window.ontoviewerToggleBridgesOnly()\""
      + " title=\"" + meetingText("Show only the relations that link two different modules.",
                                   "N'afficher que les relations qui relient deux modules différents.") + "\">"
      + (meetingBridgesOnly ? meetingText("Bridges only: on", "Ponts seulement : oui")
                            : meetingText("Bridges only: off", "Ponts seulement : non"))
      + " (" + meetingBridgeCount + ")</button></div>"
      + "<details class=\"ontoviewer-meeting-details\"" + (meetingRelationsListOpen ? " open" : "")
      + " ontoggle=\"window.ontoviewerRelationsListToggled(this.open)\">"
      + "<summary>" + meetingText("Filter by property", "Filtrer par propriété")
      + " (<span id=\"ontoviewer-property-shown\">" + shown + "</span>/" + keys.length + ")</summary>"
      + "<div class=\"ontoviewer-meeting-row\">"
      + "<button type=\"button\" onclick=\"window.ontoviewerSetAllProperties(true)\">" + meetingText("All", "Toutes") + "</button>"
      + "<button type=\"button\" onclick=\"window.ontoviewerSetAllProperties(false)\">" + meetingText("None", "Aucune") + "</button>"
      + "</div><div class=\"ontoviewer-meeting-list\">" + rows + "</div></details>";
  }

  function meetingSetHiddenProperties(hiddenKeys) {
    meetingHiddenProperties.clear();
    hiddenKeys.forEach((key) => { if (meetingProperties[key]) { meetingHiddenProperties.add(key); } });
  }

  function meetingSetBridgesOnly(enabled) {
    meetingBridgesOnly = Boolean(enabled);
    if (meetingBridgesOnly) {
      // Bridges are relations: make sure the relation toggle is not hiding them.
      if (viewMode === "tree") { treePropertyEdgesVisible = true; } else { graphPropertyEdgesVisible = true; }
      refreshPropertyToggle();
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
    panel.innerHTML = meetingHighlightPanelHtml() + meetingRelationsPanelHtml() + meetingInstancesPanelHtml();
  }

  function meetingSetInstanceSource(source, visible) {
    if (visible) { meetingHiddenSources.delete(source); } else { meetingHiddenSources.add(source); }
    meetingRefreshGraph();
    meetingRenderPanel();
  }

  window.ontoviewerSetInstanceSource = function(encodedSource, visible) {
    meetingSetInstanceSource(decodeURIComponent(encodedSource), Boolean(visible));
  };

  window.ontoviewerRemoveFocusSeed = function(encodedId) {
    const index = meetingFocusSeeds.indexOf(decodeURIComponent(encodedId));
    if (index >= 0) { meetingFocusSeeds.splice(index, 1); }
    meetingFocusChanged(false);
  };

  window.ontoviewerSetFocusDepth = function(depth) {
    meetingFocusDepth = Math.max(0, Math.min(2, Number(depth) || 0));
    meetingFocusChanged(false);
  };

  window.ontoviewerClearFocus = function() {
    meetingSetFocus([], undefined, false);
  };

  window.ontoviewerFocusSearchResult = function() {
    const nodeId = currentSearchNodeId();
    if (!nodeId || meetingFocusSeeds.indexOf(nodeId) >= 0) { return; }
    meetingFocusSeeds.push(nodeId);
    meetingFocusChanged(true);
  };

  window.ontoviewerSetPropertyVisible = function(encodedKey, visible) {
    const key = decodeURIComponent(encodedKey);
    if (visible) { meetingHiddenProperties.delete(key); } else { meetingHiddenProperties.add(key); }
    refreshEdgeVisibility();
    // The list is not re-rendered here, so it keeps its scroll position.
    const shown = document.getElementById("ontoviewer-property-shown");
    if (shown) { shown.textContent = String(Object.keys(meetingProperties).length - meetingHiddenProperties.size); }
  };

  window.ontoviewerSetAllProperties = function(visible) {
    meetingSetHiddenProperties(visible ? [] : Object.keys(meetingProperties));
    refreshEdgeVisibility();
    meetingRenderPanel();
  };

  window.ontoviewerToggleBridgesOnly = function() {
    meetingSetBridgesOnly(!meetingBridgesOnly);
    refreshEdgeVisibility();
    meetingRenderPanel();
  };

  window.ontoviewerRelationsListToggled = function(open) {
    meetingRelationsListOpen = Boolean(open);
  };

  // Programmatic entry points, for saved views and for driving the page from
  // the browser console.
  window.ontoviewerMeeting = {
    setFocus: meetingSetFocus,
    setBridgesOnly: function(enabled) {
      meetingSetBridgesOnly(enabled);
      refreshEdgeVisibility();
      meetingRenderPanel();
    },
    state: function() {
      return {
        viewMode: viewMode,
        focus: meetingFocusSeeds.slice(),
        depth: meetingFocusDepth,
        lit: meetingLitNodeIds === null ? null : Array.from(meetingLitNodeIds),
        bridgesOnly: meetingBridgesOnly,
        hiddenProperties: Array.from(meetingHiddenProperties),
        hiddenSources: Array.from(meetingHiddenSources)
      };
    }
  };

  function meetingInit() {
    meetingRenderPanel();
  }
"""
