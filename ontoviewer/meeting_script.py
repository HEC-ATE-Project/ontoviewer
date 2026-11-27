"""Browser-side layer for expert-committee sessions.

``MEETING_SCRIPT`` is spliced verbatim into the controls IIFE built by
:mod:`ontoviewer.visualize`, right after the mandala renderer, so it closes over
that IIFE's state (``network``, ``viewMode``, ``themeMode``, ``labelMode``,
``meetingData`` ...) and its helpers (``applyLabelMode``, ``applyViewMode`` ...).

It is a plain string rather than part of the controls f-string for the same
reason the mandala script is: JavaScript braces would all have to be doubled.

The existing code calls into this layer at four points, and nowhere else:

* ``meetingExtraHiddenNodeIds()`` from ``hiddenClassIds``;
* ``meetingAdjustEdge(edge, next)`` and ``meetingSyncClusterEdges()`` from
  ``refreshEdgeVisibility``;
* ``meetingDecorateNodes()`` after ``applyNodeStyle`` / ``refreshSearchHighlight``;
* ``meetingDecorateMandala(state)`` after each mandala rebuild;
* ``meetingToggleFocusSeed(nodeId)`` on shift-click;
* ``meetingInit()`` once everything else is set up.
"""

from __future__ import annotations

# French wording for the interface built by ontoviewer.visualize, keyed by the
# English text exactly as it appears in the page. Meeting mode swaps one for the
# other in place, so the existing controls need no second code path. The meeting
# layer's own controls carry both wordings themselves (meetingText).
UI_FRENCH = {
    "Graph view": "Vue graphe",
    "Family tree view": "Vue arbre",
    "Mandala view": "Vue mandala",
    "Dark mode": "Thème sombre",
    "Light mode": "Thème clair",
    "Meeting mode": "Mode comité",
    "Exit meeting mode": "Quitter le mode comité",
    "Mandala sectors": "Secteurs du mandala",
    "Clear sectors": "Effacer les secteurs",
    "No slices yet.": "Aucun secteur pour l'instant.",
    "Remove slice": "Retirer le secteur",
    "Ctrl/\u2318-click a meta class in Graph or Family tree view to add or drop a slice. "
    "Height is the layer (meta / ontology / individuals); distance from the axis is how "
    "specialised a class is; the axis holds what every slice shares.": (
        "Ctrl/\u2318-clic sur une classe méta, en vue graphe ou arbre, pour ajouter ou retirer un "
        "secteur. La hauteur donne la couche (méta / ontologie / individus) ; la distance à l'axe "
        "dit à quel point une classe est spécialisée ; l'axe porte ce que tous les secteurs partagent."
    ),
    "Layers": "Couches",
    "Meta": "Méta",
    "Ontology": "Ontologie",
    "Hidden": "Masquée",
    "Move an ontology between the top (meta) and middle (ontology) discs, or hide it.": (
        "Déplacer une ontologie entre le disque du haut (méta) et celui du milieu (ontologie), "
        "ou la masquer."
    ),
    "Ctrl/\u2318-click meta-ontology classes in Graph view or Family tree view to pick the pizza "
    "slices, then the layers arrange themselves around them.": (
        "Ctrl/\u2318-clic sur des classes de la méta-ontologie, en vue graphe ou arbre, pour choisir "
        "les secteurs ; les couches s'organisent ensuite autour d'eux."
    ),
    "Search nodes": "Rechercher un nœud",
    "Previous search result": "Résultat précédent",
    "Next search result": "Résultat suivant",
    "No search": "Aucune recherche",
    "0 results": "0 résultat",
    "Attach ontology nodes": "Afficher les nœuds d'ontologie",
    "Detach ontology nodes": "Masquer les nœuds d'ontologie",
    "Collapse by ontology": "Replier par module",
    "Expand all": "Tout déplier",
    "Hide relation edges": "Masquer les arêtes de relation",
    "Show relation edges": "Afficher les arêtes de relation",
    "Show or hide all non-subclass ontology relations such as has part, referenced by, "
    "references, applies to, and similar property-based links.": (
        "Afficher ou masquer toutes les relations autres que « sous-classe de » : has part, "
        "referenced by, references, applies to et les autres liens portés par une propriété."
    ),
    "Show raw labels": "Afficher les identifiants",
    "Show human labels": "Afficher les libellés",
    "Legend": "Légende",
    "Ontology node": "Nœud d'ontologie (module)",
    "Class node (dot in graph view, box in family-tree view)": (
        "Classe (point en vue graphe, boîte en vue arbre)"
    ),
    "subclass edge": "arête « sous-classe de »",
    "property/restriction relation edge (hidden by default in family-tree view)": (
        "arête de relation, propriété ou restriction (masquée par défaut en vue arbre)"
    ),
    "ontology imports ontology edge": "arête d'import entre ontologies",
    "ontology defines root class edge": "arête « l'ontologie définit cette classe racine »",
    "Click a class node to fold or unfold its descendant subclass tree.": (
        "Cliquer sur une classe pour replier ou déplier ses sous-classes."
    ),
    "Click an ontology in the legend to collapse or expand only that ontology.": (
        "Cliquer sur un module dans la légende pour replier ou déplier ce seul module."
    ),
    "Gray dashed links connect an ontology node to the root classes defined in that ontology.": (
        "Les liens gris en pointillés relient un nœud d'ontologie aux classes racines qu'elle définit."
    ),
    "Use ontology collapse only for high-level overview.": (
        "Le repli par module sert surtout à obtenir une vue d'ensemble."
    ),
    "Use Show/Hide relation edges to toggle all non-subclass ontology relations such as has part, "
    "referenced by, references, and applies to. Family-tree view hides them by default so the "
    "hierarchy stays readable.": (
        "Afficher/Masquer les arêtes de relation agit sur toutes les relations autres que "
        "« sous-classe de » (has part, referenced by, references, applies to...). La vue arbre "
        "les masque par défaut pour que la hiérarchie reste lisible."
    ),
    "Ontology Colors": "Couleurs des modules",
    "Collapse": "Replier",
    "Expand": "Déplier",
    "Collapse this ontology": "Replier ce module",
    "Expand this ontology": "Déplier ce module",
    "Unresolved imported ontology": "Ontologie importée non résolue",
    "No loaded ontologies": "Aucune ontologie chargée",
    # Mandala info panel and disc captions.
    "individual": "individu",
    "class": "classe",
    "meta layer": "couche méta",
    "ontology layer": "couche ontologie",
    "individuals layer": "couche des individus",
    "on the axis (shared by every slice)": "sur l'axe (commun à tous les secteurs)",
    "Meta core": "Noyau méta",
    "Domain core": "Noyau métier",
    "Individuals": "Individus",
    "The 3D runtime failed to load, so the mandala view is unavailable.": (
        "Le moteur 3D n'a pas pu être chargé : la vue mandala est indisponible."
    ),
    "This browser could not create a WebGL context, so the mandala view is unavailable.": (
        "Ce navigateur n'a pas pu créer de contexte WebGL : la vue mandala est indisponible."
    ),
}
# Texts made of a fixed prefix followed by a value, as (English, French) prefixes.
UI_FRENCH_PREFIXES = [
    ("slice: ", "secteur : "),
    ("also under: ", "aussi sous : "),
    ("type: ", "type : "),
]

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
#ontoviewer-views-bar {
  position: fixed;
  top: 8px;
  left: 8px;
  z-index: 998;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  max-width: calc(100vw - 392px);
  font-family: sans-serif;
}
#ontoviewer-views-bar:empty {
  display: none;
}
#ontoviewer-views-bar button {
  padding: 5px 10px;
  border: 1px solid var(--ov-border-strong);
  border-radius: 8px;
  background: var(--ov-panel-bg);
  color: var(--ov-button-text);
  font-size: 13px;
  cursor: pointer;
  box-shadow: 0 2px 8px var(--ov-shadow);
}
#ontoviewer-views-bar button.ontoviewer-meeting-on {
  border-color: #2563eb;
  background: #2563eb;
  color: #ffffff;
  font-weight: 600;
}
#ontoviewer-views-bar kbd {
  margin-right: 6px;
  padding: 0 5px;
  border: 1px solid currentColor;
  border-radius: 4px;
  font: inherit;
  font-size: 11px;
  opacity: 0.75;
}
@media (max-width: 1100px) {
  #ontoviewer-views-bar {
    max-width: calc(100vw - 16px);
  }
}
#ontoviewer-panel-handle {
  position: fixed;
  top: 50%;
  right: 360px;
  z-index: 1000;
  width: 22px;
  height: 64px;
  margin-top: -32px;
  padding: 0;
  border: 1px solid var(--ov-border-strong);
  border-right: 0;
  border-radius: 8px 0 0 8px;
  background: var(--ov-panel-bg);
  color: var(--ov-text);
  font-size: 14px;
  cursor: pointer;
}
body.ontoviewer-panel-collapsed #ontoviewer-panel-handle {
  right: 0;
}
body.ontoviewer-panel-collapsed .ontoviewer-controls {
  display: none;
}
body.ontoviewer-panel-collapsed #mynetwork {
  width: 100vw !important;
  height: 100vh !important;
}
body.ontoviewer-panel-collapsed #ontoviewer-mandala {
  width: 100vw;
  height: 100vh;
}
body.ontoviewer-panel-collapsed #ontoviewer-views-bar {
  max-width: calc(100vw - 48px);
}
@media (max-width: 1100px) {
  #ontoviewer-panel-handle {
    top: auto;
    right: 8px;
    bottom: 260px;
    width: 64px;
    height: 22px;
    margin-top: 0;
    border: 1px solid var(--ov-border-strong);
    border-bottom: 0;
    border-radius: 8px 8px 0 0;
  }
  body.ontoviewer-panel-collapsed #ontoviewer-panel-handle {
    right: 8px;
    bottom: 0;
  }
}
/* Meeting mode: the page is read from the back of a room. */
body.ontoviewer-meeting .ontoviewer-controls {
  font-size: 15px;
}
body.ontoviewer-meeting .ontoviewer-controls button,
body.ontoviewer-meeting .ontoviewer-controls .ontoviewer-legend-row,
body.ontoviewer-meeting .ontoviewer-controls .ontoviewer-legend-hint,
body.ontoviewer-meeting .ontoviewer-controls .ontoviewer-legend-title,
body.ontoviewer-meeting .ontoviewer-controls .ontoviewer-ontology-entry,
body.ontoviewer-meeting .ontoviewer-meeting-check,
body.ontoviewer-meeting .ontoviewer-meeting-row,
body.ontoviewer-meeting .ontoviewer-meeting-chip,
body.ontoviewer-meeting .ontoviewer-meeting-details > summary {
  font-size: 15px;
}
body.ontoviewer-meeting #ontoviewer-views-bar button {
  padding: 8px 14px;
  font-size: 18px;
}
body.ontoviewer-meeting #ontoviewer-views-bar kbd {
  font-size: 14px;
}
body.ontoviewer-meeting .ontoviewer-mandala-info {
  max-width: 480px;
  font-size: 18px;
}
body.ontoviewer-meeting #ontoviewer-label-toggle {
  display: none;
}
.ontoviewer-shortcuts {
  margin: 4px 0;
  font-size: 12px;
  color: var(--ov-text-muted);
  line-height: 1.7;
}
.ontoviewer-shortcuts kbd {
  padding: 0 5px;
  border: 1px solid var(--ov-border-strong);
  border-radius: 4px;
  font: inherit;
  font-size: 11px;
  color: var(--ov-text);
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
  const meetingFrench = meetingData.frenchUi || {};
  const meetingEnglish = {};
  Object.keys(meetingFrench).forEach((english) => { meetingEnglish[meetingFrench[english]] = english; });
  const meetingFrenchPrefixes = meetingData.frenchUiPrefixes || [];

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

  // ---- Saved views ---------------------------------------------------------
  const meetingViews = Array.isArray(meetingData.views) ? meetingData.views : [];
  let meetingCurrentViewIndex = -1;
  // Lower-cased name -> node ids, so views can name nodes by IRI, raw label or
  // human label without caring about case.
  const meetingNodeIdsByName = {};
  network.body.data.nodes.forEach((node) => {
    if (!node.isClassNode) { return; }
    [node.id, node.rawLabel, node.humanLabel].forEach((name) => {
      if (!name) { return; }
      const key = String(name).toLowerCase();
      if (!meetingNodeIdsByName[key]) { meetingNodeIdsByName[key] = []; }
      if (meetingNodeIdsByName[key].indexOf(node.id) < 0) { meetingNodeIdsByName[key].push(node.id); }
    });
  });

  function meetingText(en, fr) {
    return meetingMode ? fr : en;
  }

  // ---- Interface language --------------------------------------------------
  // The regular controls are written in English. In meeting mode their text is
  // swapped in place, and swapped back on the way out.
  function meetingTranslate(text, toFrench) {
    const trimmed = String(text || "").trim();
    if (!trimmed) { return text; }
    const table = toFrench ? meetingFrench : meetingEnglish;
    if (Object.prototype.hasOwnProperty.call(table, trimmed)) {
      return text.replace(trimmed, table[trimmed]);
    }
    for (let i = 0; i < meetingFrenchPrefixes.length; i++) {
      const from = meetingFrenchPrefixes[i][toFrench ? 0 : 1];
      const to = meetingFrenchPrefixes[i][toFrench ? 1 : 0];
      if (trimmed.indexOf(from) === 0) { return text.replace(from, to); }
    }
    const results = toFrench ? /^(\d+) results$/.exec(trimmed) : /^(\d+) résultats?$/.exec(trimmed);
    if (results) {
      const count = Number(results[1]);
      return text.replace(trimmed, toFrench
        ? count + (count > 1 ? " résultats" : " résultat")
        : count + " results");
    }
    return text;
  }

  function meetingTranslateTree(root, toFrench) {
    if (!root) { return; }
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const textNodes = [];
    while (walker.nextNode()) { textNodes.push(walker.currentNode); }
    textNodes.forEach((textNode) => {
      const next = meetingTranslate(textNode.nodeValue, toFrench);
      if (next !== textNode.nodeValue) { textNode.nodeValue = next; }
    });
    const elements = [root].concat(Array.from(root.querySelectorAll("[title], [placeholder], [aria-label]")));
    elements.forEach((element) => {
      ["title", "placeholder", "aria-label"].forEach((attribute) => {
        if (!element.hasAttribute || !element.hasAttribute(attribute)) { return; }
        const current = element.getAttribute(attribute);
        const next = meetingTranslate(current, toFrench);
        if (next !== current) { element.setAttribute(attribute, next); }
      });
    });
  }

  function meetingTranslatedRoots() {
    return [
      document.querySelector(".ontoviewer-controls"),
      document.getElementById("ontoviewer-mandala-info"),
      document.getElementById("ontoviewer-mandala-empty")
    ].filter(Boolean);
  }

  let meetingLanguageObserver = null;
  function meetingApplyLanguage() {
    meetingTranslatedRoots().forEach((root) => meetingTranslateTree(root, meetingMode));
    document.documentElement.lang = meetingMode ? "fr" : "en";
    if (meetingMode && !meetingLanguageObserver && typeof MutationObserver === "function") {
      // The regular code keeps rewriting its buttons in English; translate
      // again whenever it does. Translated text matches nothing in the table,
      // so the observer's own writes settle after one pass.
      meetingLanguageObserver = new MutationObserver(function() {
        if (!meetingMode) { return; }
        meetingTranslatedRoots().forEach((root) => meetingTranslateTree(root, true));
        meetingLanguageObserver.takeRecords();
      });
      meetingTranslatedRoots().forEach((root) => {
        meetingLanguageObserver.observe(root, {
          childList: true, subtree: true, characterData: true,
          attributes: true, attributeFilter: ["title", "placeholder", "aria-label"]
        });
      });
    }
  }

  // Caption drawn on a mandala disc; canvas text cannot be swapped afterwards.
  function meetingMandalaCaption(text) {
    return meetingMode ? meetingTranslate(text, true) : text;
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
    if (meetingMode && next.font) {
      next.font = Object.assign({}, next.font, { size: 20 });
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

  // A folded module replaces the edges that reach into it with stand-ins that
  // vis-network creates once and never refreshes. Copy onto each stand-in the
  // visibility and dimming of the edges it stands for.
  function meetingSyncClusterEdges() {
    if (viewMode !== "graph" || clusterIds.size === 0) { return; }
    const edgesDs = network.body.data.edges;
    const resolve = function(edgeId, seen) {
      const item = edgesDs.get(edgeId);
      if (item) { return [item]; }
      const inner = network.body.edges[edgeId];
      if (!inner || seen[edgeId] || !Array.isArray(inner.clusteringEdgeReplacingIds)) { return []; }
      seen[edgeId] = true;
      let found = [];
      inner.clusteringEdgeReplacingIds.forEach((id) => { found = found.concat(resolve(id, seen)); });
      return found;
    };
    let changed = false;
    Object.keys(network.body.edges).forEach((edgeId) => {
      const inner = network.body.edges[edgeId];
      if (!Array.isArray(inner.clusteringEdgeReplacingIds) || inner.clusteringEdgeReplacingIds.length === 0) { return; }
      const bases = resolve(edgeId, {});
      if (bases.length === 0) { return; }
      const shown = bases.filter((base) => !base.hidden);
      const reference = shown[0] || bases[0];
      const dimmed = shown.length > 0 && shown.every((base) => {
        return base.color && typeof base.color === "object" && base.color.opacity < 1;
      });
      const colour = reference.color && typeof reference.color === "object" ? reference.color.color : reference.color;
      const options = { hidden: shown.length === 0, color: { color: colour, opacity: dimmed ? 0.06 : 1 } };
      if (reference.font) { options.font = reference.font; }
      inner.setOptions(options);
      changed = true;
    });
    if (changed) { network.redraw(); }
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
        if (meetingMode) { object.scale.multiplyScalar(1.5); }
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
    panel.innerHTML = meetingHighlightPanelHtml() + meetingRelationsPanelHtml() + meetingInstancesPanelHtml()
      + meetingShortcutsPanelHtml();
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

  function meetingResolveNodeIds(names) {
    const ids = [];
    (names || []).forEach((name) => {
      (meetingNodeIdsByName[String(name).toLowerCase()] || []).forEach((id) => {
        if (ids.indexOf(id) < 0) { ids.push(id); }
      });
    });
    return ids;
  }

  function meetingStripExtension(name) {
    return String(name).replace(/\.[a-z0-9]+$/i, "");
  }

  // Ontology groups (modules) named by short label, with or without extension.
  function meetingResolveGroupIds(names) {
    const wanted = (names || []).map((name) => String(name).toLowerCase());
    const ids = [];
    Object.keys(groupLabels).forEach((groupId) => {
      const label = String(groupLabels[groupId]).toLowerCase();
      if (wanted.indexOf(label) >= 0 || wanted.indexOf(meetingStripExtension(label)) >= 0) { ids.push(groupId); }
    });
    network.body.data.nodes.forEach((node) => {
      if (node.isOntologyNode && wanted.indexOf(String(node.ontologyIri).toLowerCase()) >= 0
          && ids.indexOf(node.ontologyGroup) < 0) {
        ids.push(node.ontologyGroup);
      }
    });
    return ids;
  }

  function meetingViewCollapsedGroups(view) {
    const modules = view.modules || {};
    const collapsed = meetingResolveGroupIds(modules.collapsed);
    const expanded = meetingResolveGroupIds(modules.expanded);
    // Only "expanded" given: everything else folds away. Otherwise only the
    // modules listed as collapsed do.
    if ((modules.collapsed || []).length === 0 && (modules.expanded || []).length > 0) {
      return Object.keys(groupLabels).filter((groupId) => expanded.indexOf(groupId) < 0);
    }
    return collapsed.filter((groupId) => expanded.indexOf(groupId) < 0);
  }

  function meetingApplyViewInstances(view) {
    meetingHiddenSources.clear();
    if (view.instances === null || view.instances === undefined) { return; }
    const wanted = view.instances.map((name) => String(name).toLowerCase());
    meetingSourceNames().forEach((source) => {
      if (source === "") { return; }
      const lower = source.toLowerCase();
      if (wanted.indexOf(lower) < 0 && wanted.indexOf(meetingStripExtension(lower)) < 0) {
        meetingHiddenSources.add(source);
      }
    });
  }

  function meetingApplyViewModules(view, mode) {
    const collapsed = meetingViewCollapsedGroups(view);
    if (mode === "mandala") {
      // The mandala has no folded state: a collapsed module is simply left out.
      (mandalaData.ontologies || []).forEach((onto) => {
        let groupId = null;
        network.body.data.nodes.forEach((node) => {
          if (node.isOntologyNode && node.ontologyIri === onto.iri) { groupId = node.ontologyGroup; }
        });
        if (groupId !== null && collapsed.indexOf(groupId) >= 0) {
          layerOverrides[onto.iri] = "hidden";
        } else if (layerOverrides[onto.iri] === "hidden") {
          delete layerOverrides[onto.iri];
        }
      });
      const sectors = meetingResolveNodeIds(view.sectors);
      if (sectors.length > 0) {
        selectedSectors.length = 0;
        sectors.forEach((id) => {
          if (mandalaClassById[id] && mandalaEffectiveLayer(mandalaClassById[id]) === "meta") { selectedSectors.push(id); }
        });
      }
      for (let i = selectedSectors.length - 1; i >= 0; i--) {
        const cls = mandalaClassById[selectedSectors[i]];
        if (!cls || mandalaEffectiveLayer(cls) !== "meta") { selectedSectors.splice(i, 1); }
      }
      renderSectorChips();
      renderLayerOverrides();
      return;
    }
    let changed = collapsedClassNodes.size > 0;
    collapsedClassNodes.clear();
    Array.from(collapsedOntologyGroups).forEach((groupId) => {
      if (collapsed.indexOf(groupId) < 0) { expandOntologyGroup(groupId); changed = true; }
    });
    collapsed.forEach((groupId) => {
      if (!collapsedOntologyGroups.has(groupId)) {
        collapseGroup(groupId, groupLabels[groupId] || "Ontology");
        changed = true;
      }
    });
    if (changed) {
      applyLabelMode(labelMode);
      refreshCollapseToggle();
      refreshOntologyLegendControls();
      if (mode === "graph") { refreshAfterOntologyToggle(); }
    }
  }

  function meetingApplyViewEdges(view, mode) {
    const edges = view.edges || { mode: "all", properties: [] };
    const showRelations = edges.mode !== "none";
    if (mode === "tree") { treePropertyEdgesVisible = showRelations; }
    if (mode === "graph") { graphPropertyEdgesVisible = showRelations; }
    meetingBridgesOnly = edges.mode === "bridges";
    if (edges.mode === "list") {
      const wanted = (edges.properties || []).map((name) => String(name).toLowerCase());
      meetingSetHiddenProperties(Object.keys(meetingProperties).filter((key) => {
        return wanted.indexOf(key.toLowerCase()) < 0
          && wanted.indexOf(String(meetingProperties[key].label).toLowerCase()) < 0;
      }));
    } else {
      meetingSetHiddenProperties([]);
    }
    refreshPropertyToggle();
  }

  // Switch to a saved view. Everything it needs is already in the page.
  function meetingApplyView(index) {
    const view = meetingViews[index];
    if (!view) { return false; }
    meetingCurrentViewIndex = index;
    const mode = view.type === "mandala" && !mandalaEnabled ? "graph" : view.type;

    meetingApplyViewInstances(view);
    if (mode !== viewMode) { applyViewMode(mode); }
    meetingApplyViewModules(view, mode);
    meetingApplyViewEdges(view, mode);

    meetingFocusSeeds.length = 0;
    meetingResolveNodeIds(view.highlight).forEach((id) => { meetingFocusSeeds.push(id); });
    meetingFocusDepth = view.depth === 0 || view.depth === 2 ? view.depth : 1;
    meetingRecomputeLit();

    meetingRefreshGraph();
    meetingRenderPanel();
    meetingRenderViewsBar();
    window.setTimeout(meetingFitToLit, mode === "tree" ? 200 : 500);
    return true;
  }

  function meetingStepView(direction) {
    if (meetingViews.length === 0) { return; }
    const start = meetingCurrentViewIndex < 0 ? (direction > 0 ? -1 : 0) : meetingCurrentViewIndex;
    meetingApplyView((start + direction + meetingViews.length) % meetingViews.length);
  }

  function meetingRenderViewsBar() {
    let bar = document.getElementById("ontoviewer-views-bar");
    if (!bar) {
      bar = document.createElement("div");
      bar.id = "ontoviewer-views-bar";
      document.body.appendChild(bar);
    }
    bar.innerHTML = meetingViews.map((view, index) => {
      const on = index === meetingCurrentViewIndex ? " class=\"ontoviewer-meeting-on\"" : "";
      const hint = index < 9 ? "<kbd>" + (index + 1) + "</kbd>" : "";
      return "<button type=\"button\"" + on + " onclick=\"window.ontoviewerApplyView(" + index + ")\">"
        + hint + meetingEscape(view.name) + "</button>";
    }).join("");
  }

  // ---- Meeting mode --------------------------------------------------------
  function meetingShortcutsPanelHtml() {
    const rows = [];
    if (meetingViews.length > 0) {
      rows.push(["1-9", meetingText("open a saved view", "ouvrir une vue enregistrée")]);
      rows.push([meetingText("PgDn / N", "Pg suiv. / N"), meetingText("next view", "vue suivante")]);
      rows.push([meetingText("PgUp / P", "Pg préc. / P"), meetingText("previous view", "vue précédente")]);
    }
    rows.push(["R", meetingText("recentre", "recentrer")]);
    rows.push(["E", meetingText("show or hide relation edges", "afficher ou masquer les arêtes de relation")]);
    rows.push(["F", meetingText("full screen", "plein écran")]);
    rows.push(["H", meetingText("show or hide this panel", "afficher ou masquer ce panneau")]);
    rows.push(["M", meetingText("meeting mode", "mode comité")]);
    return "<hr /><div class=\"ontoviewer-legend-title\">" + meetingText("Keyboard shortcuts", "Raccourcis clavier") + "</div>"
      + "<div class=\"ontoviewer-shortcuts\">"
      + rows.map((row) => "<kbd>" + row[0] + "</kbd> " + meetingEscape(row[1])).join("<br />")
      + "</div>";
  }

  function meetingSetPanelCollapsed(collapsed) {
    document.body.classList.toggle("ontoviewer-panel-collapsed", Boolean(collapsed));
    const handle = document.getElementById("ontoviewer-panel-handle");
    if (handle) {
      handle.textContent = collapsed ? "\u2039" : "\u203a";
      handle.title = collapsed
        ? meetingText("Show the control panel (H)", "Afficher le panneau de contrôle (H)")
        : meetingText("Hide the control panel (H)", "Masquer le panneau de contrôle (H)");
    }
    // Both canvases size themselves on window resize.
    window.dispatchEvent(new Event("resize"));
    if (viewMode !== "mandala") { network.redraw(); }
  }

  function meetingTogglePanel() {
    meetingSetPanelCollapsed(!document.body.classList.contains("ontoviewer-panel-collapsed"));
  }

  function meetingRefreshModeButton() {
    const button = document.getElementById("ontoviewer-meeting-toggle");
    if (button) {
      button.textContent = meetingMode
        ? meetingTranslate("Exit meeting mode", true)
        : "Meeting mode";
    }
  }

  // Presentation mode for a projected screen: larger nodes and text, dark
  // theme, human-readable labels, French interface, control panel folded away.
  function meetingSetMode(enabled) {
    meetingMode = Boolean(enabled);
    document.body.classList.toggle("ontoviewer-meeting", meetingMode);
    if (meetingMode) {
      if (themeMode !== "dark") { applyTheme("dark", true); }
      labelMode = "human";
    }
    meetingApplyLanguage();
    meetingRefreshModeButton();
    meetingRenderPanel();
    meetingRenderViewsBar();
    meetingSetPanelCollapsed(meetingMode);
    meetingRefreshGraph();
  }

  function meetingToggleFullscreen() {
    try {
      if (document.fullscreenElement) {
        document.exitFullscreen();
      } else if (document.documentElement.requestFullscreen) {
        const request = document.documentElement.requestFullscreen();
        if (request && request.catch) { request.catch(function() {}); }
      }
    } catch (error) {
      // Full screen can be refused (embedded preview, browser policy): ignore.
    }
  }

  function meetingRecentre() {
    if (viewMode === "mandala") {
      if (mandala) {
        mandala.camera.position.set(2.6, 2.1, 3.6);
        mandala.controls.target.set(0, 0, 0);
        mandala.controls.update();
      }
      return;
    }
    meetingFitToLit();
  }

  function meetingTypingTarget(event) {
    const target = event.target;
    if (!target || !target.tagName) { return false; }
    const tag = target.tagName.toLowerCase();
    return tag === "input" || tag === "textarea" || tag === "select" || target.isContentEditable;
  }

  function meetingHandleKey(event) {
    if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey || meetingTypingTarget(event)) {
      return;
    }
    // event.code, not event.key: on an AZERTY keyboard the digit row types
    // "&", "é", ... unless Shift is held, but the physical key is still Digit1.
    const digit = /^(?:Digit|Numpad)([1-9])$/.exec(event.code || "");
    const letter = String(event.key || "").toLowerCase();
    let handled = true;
    if (digit && !event.shiftKey && Number(digit[1]) <= meetingViews.length) {
      meetingApplyView(Number(digit[1]) - 1);
    } else if ((event.key === "PageDown" || letter === "n") && meetingViews.length > 0) {
      meetingStepView(1);
    } else if ((event.key === "PageUp" || letter === "p") && meetingViews.length > 0) {
      meetingStepView(-1);
    } else if (letter === "r") {
      meetingRecentre();
    } else if (letter === "e") {
      if (viewMode !== "mandala") { window.ontoviewerToggleTreeRelations(); }
    } else if (letter === "f") {
      meetingToggleFullscreen();
    } else if (letter === "h") {
      meetingTogglePanel();
    } else if (letter === "m") {
      meetingSetMode(!meetingMode);
    } else {
      handled = false;
    }
    if (handled) {
      // Handled keys stop here: vis-network would otherwise also zoom on
      // PageUp/PageDown, which presentation remotes send.
      event.preventDefault();
      event.stopPropagation();
    }
  }

  window.ontoviewerApplyView = function(index) {
    meetingApplyView(Number(index));
  };

  window.ontoviewerToggleMeeting = function() {
    meetingSetMode(!meetingMode);
  };

  window.ontoviewerTogglePanel = function() {
    meetingTogglePanel();
  };

  // Programmatic entry points, for saved views and for driving the page from
  // the browser console.
  window.ontoviewerMeeting = {
    applyView: meetingApplyView,
    stepView: meetingStepView,
    views: function() { return meetingViews.map((view) => view.name); },
    setFocus: meetingSetFocus,
    setMode: meetingSetMode,
    setBridgesOnly: function(enabled) {
      meetingSetBridgesOnly(enabled);
      refreshEdgeVisibility();
      meetingRenderPanel();
    },
    state: function() {
      return {
        viewMode: viewMode,
        meeting: meetingMode,
        theme: themeMode,
        labels: labelMode,
        panelCollapsed: document.body.classList.contains("ontoviewer-panel-collapsed"),
        view: meetingCurrentViewIndex,
        collapsed: Array.from(collapsedOntologyGroups).map((groupId) => groupLabels[groupId] || groupId),
        relationsVisible: currentPropertyEdgesVisible(),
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
    const handle = document.createElement("button");
    handle.id = "ontoviewer-panel-handle";
    handle.type = "button";
    handle.addEventListener("click", meetingTogglePanel);
    document.body.appendChild(handle);
    meetingSetPanelCollapsed(false);
    meetingRenderPanel();
    meetingRenderViewsBar();
    // Capture phase, so a handled key never reaches vis-network's own bindings.
    window.addEventListener("keydown", meetingHandleKey, true);
    if (meetingData.meeting) {
      meetingSetMode(true);
    }
    if (meetingViews.length > 0) {
      // Wait for the first layout before applying the opening view: folding
      // modules or leaving the graph view freezes the positions as they are.
      let opened = false;
      const openFirstView = function() {
        if (opened) { return; }
        opened = true;
        meetingApplyView(0);
      };
      network.once("stabilizationIterationsDone", function() { window.setTimeout(openFirstView, 50); });
      window.setTimeout(openFirstView, 8000);
    }
  }
"""
