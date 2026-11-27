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
* ``meetingStorageWarning`` is not a hook: annotations talk to ``localStorage``
  on their own, always inside try/catch;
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
#ontoviewer-annotation-backdrop {
  position: fixed;
  inset: 0;
  z-index: 2000;
  display: none;
  align-items: center;
  justify-content: center;
  background: rgba(2, 6, 23, 0.45);
  font-family: sans-serif;
}
#ontoviewer-annotation-backdrop.is-open {
  display: flex;
}
#ontoviewer-annotation-dialog {
  width: min(560px, calc(100vw - 32px));
  max-height: calc(100vh - 32px);
  overflow: auto;
  padding: 16px 18px;
  border: 1px solid var(--ov-border-strong);
  border-radius: 12px;
  background: var(--ov-panel-bg);
  color: var(--ov-text);
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.45);
  font-size: 15px;
}
#ontoviewer-annotation-dialog h2 {
  margin: 0 0 2px;
  font-size: 19px;
}
#ontoviewer-annotation-dialog .ontoviewer-annotation-sub {
  margin: 0 0 10px;
  color: var(--ov-text-soft);
  font-size: 13px;
}
#ontoviewer-annotation-dialog label {
  display: block;
  margin: 8px 0 3px;
  font-size: 13px;
  font-weight: 600;
  color: var(--ov-text-muted);
}
#ontoviewer-annotation-dialog input[type="text"],
#ontoviewer-annotation-dialog select,
#ontoviewer-annotation-dialog textarea {
  width: 100%;
  padding: 7px 9px;
  border: 1px solid var(--ov-border-strong);
  border-radius: 8px;
  background: var(--ov-button-bg);
  color: var(--ov-text);
  font-size: 15px;
}
#ontoviewer-annotation-dialog textarea {
  min-height: 84px;
  resize: vertical;
}
.ontoviewer-annotation-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 12px;
}
.ontoviewer-annotation-judgements {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}
.ontoviewer-annotation-judgements button {
  padding: 10px 6px;
  border: 2px solid var(--ov-border-strong);
  border-radius: 10px;
  background: var(--ov-button-bg);
  color: var(--ov-text);
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
}
.ontoviewer-annotation-judgements button.is-selected {
  color: #ffffff;
}
.ontoviewer-annotation-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}
.ontoviewer-annotation-actions button {
  padding: 8px 14px;
  border: 1px solid var(--ov-border-strong);
  border-radius: 8px;
  background: var(--ov-button-bg);
  color: var(--ov-button-text);
  font-size: 15px;
  cursor: pointer;
}
.ontoviewer-annotation-actions button.is-primary {
  border-color: #2563eb;
  background: #2563eb;
  color: #ffffff;
  font-weight: 600;
}
.ontoviewer-annotation-actions button.is-danger {
  margin-left: auto;
  color: #dc2626;
}
.ontoviewer-annotation-error {
  min-height: 18px;
  margin-top: 8px;
  color: #dc2626;
  font-size: 13px;
}
#ontoviewer-annotation-counter {
  position: fixed;
  left: calc((100vw - 360px) / 2);
  bottom: 10px;
  z-index: 998;
  display: none;
  align-items: center;
  gap: 12px;
  transform: translateX(-50%);
  padding: 6px 12px;
  border: 1px solid var(--ov-border-strong);
  border-radius: 999px;
  background: var(--ov-panel-bg);
  color: var(--ov-text);
  box-shadow: 0 2px 10px var(--ov-shadow);
  font-family: sans-serif;
  font-size: 13px;
  white-space: nowrap;
}
#ontoviewer-annotation-counter.is-shown {
  display: flex;
}
body.ontoviewer-panel-collapsed #ontoviewer-annotation-counter {
  left: 50vw;
}
body.ontoviewer-meeting #ontoviewer-annotation-counter {
  font-size: 18px;
  padding: 8px 16px;
}
#ontoviewer-annotation-counter button {
  padding: 2px 8px;
  border: 1px solid var(--ov-border-strong);
  border-radius: 6px;
  background: var(--ov-button-bg);
  color: var(--ov-button-text);
  font: inherit;
  cursor: pointer;
}
.ontoviewer-dot {
  display: inline-block;
  width: 0.8em;
  height: 0.8em;
  margin-right: 4px;
  border-radius: 50%;
  vertical-align: baseline;
}
@media (max-width: 1100px) {
  #ontoviewer-annotation-counter {
    left: 50vw;
    bottom: 270px;
  }
  body.ontoviewer-panel-collapsed #ontoviewer-annotation-counter {
    bottom: 10px;
  }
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
.ontoviewer-node-ghost {
  display: inline-block;
  width: 13px;
  height: 13px;
  margin: 0 3px;
  border: 2px dashed #64748b;
  border-radius: 50%;
  background: rgba(148, 163, 184, 0.14);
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

  // ---- Proposed (missing) classes -----------------------------------------
  let meetingGhostCount = 0;
  let meetingGhostsHidden = false;
  network.body.data.nodes.forEach((node) => { if (node.isGhostNode) { meetingGhostCount += 1; } });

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
    if (meetingHiddenSources.size > 0) {
      Object.keys(meetingSourcesByIndividual).forEach((nodeId) => {
        if (!meetingIndividualVisible(nodeId)) { hidden.push(nodeId); }
      });
    }
    if (meetingGhostsHidden) {
      network.body.data.nodes.forEach((node) => { if (node.isGhostNode) { hidden.push(node.id); } });
    }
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
      } else if (node.isGhostNode) {
        // Proposed classes keep a dashed outline in both layouts.
        update.shapeProperties = { borderDashes: [6, 4] };
        update.borderWidth = 2 + emphasis;
        if (!tree) { update.size = 16 * graphScale; }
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
    meetingBindMandalaContextMenu(state);
    const badges = meetingBadgeJudgements();
    const badgeMeshes = [];
    state.contentGroup.children.forEach((object) => {
      const data = object.userData || {};
      if (!object.material) { return; }
      if (data.node) {
        const dimmed = lit !== null && !lit.has(data.node.id);
        object.material.transparent = dimmed;
        object.material.opacity = dimmed ? 0.1 : 1;
        object.material.depthWrite = !dimmed;
        if (meetingMode) { object.scale.multiplyScalar(1.5); }
        if (badges[data.node.id] !== undefined) {
          // The annotation dot: a small flat-coloured sphere just above the node.
          const badge = new THREE.Mesh(
            new THREE.SphereGeometry(meetingMode ? 0.02 : 0.014, 10, 10),
            new THREE.MeshBasicMaterial({ color: new THREE.Color(meetingJudgementColor(badges[data.node.id])) })
          );
          badge.position.copy(object.position);
          badge.position.y += meetingMode ? 0.07 : 0.05;
          badge.userData = { pick: false };
          badgeMeshes.push(badge);
        }
      } else if (data.edge) {
        if (data.baseOpacity === undefined) { data.baseOpacity = object.material.opacity; }
        const edgeLit = lit === null || (lit.has(data.edge.from) && lit.has(data.edge.to));
        object.material.opacity = edgeLit ? data.baseOpacity : 0.04;
      }
    });
    badgeMeshes.forEach((badge) => state.contentGroup.add(badge));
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

  function meetingGhostsPanelHtml() {
    if (meetingGhostCount === 0) { return ""; }
    return "<hr /><div class=\"ontoviewer-legend-title\">" + meetingText("Proposed classes", "Classes proposées") + "</div>"
      + "<label class=\"ontoviewer-meeting-check\"><input type=\"checkbox\"" + (meetingGhostsHidden ? "" : " checked")
      + " onchange=\"window.ontoviewerSetGhostsVisible(this.checked)\" /><span>"
      + meetingText("Show the classes proposed as missing", "Afficher les classes proposées comme manquantes")
      + "</span><span class=\"ontoviewer-meeting-count\">" + meetingGhostCount + "</span></label>"
      + "<div class=\"ontoviewer-legend-row\"><span class=\"ontoviewer-node-ghost\"></span> "
      + meetingText("Proposed class, not in the ontology (dashed outline)",
                    "Classe proposée, absente de l'ontologie (contour en pointillés)") + "</div>";
  }

  window.ontoviewerSetGhostsVisible = function(visible) {
    meetingGhostsHidden = !visible;
    meetingRefreshGraph();
  };

  function meetingRenderPanel() {
    const panel = document.getElementById("ontoviewer-meeting-panel");
    if (!panel) { return; }
    panel.innerHTML = meetingHighlightPanelHtml() + meetingRelationsPanelHtml() + meetingInstancesPanelHtml()
      + meetingGhostsPanelHtml()
      + meetingAnnotationsPanelHtml() + meetingExportPanelHtml() + meetingShortcutsPanelHtml();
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
    meetingRenderCounter();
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
    rows.push(["S", meetingText("save the view as a PNG image", "enregistrer la vue en image PNG")]);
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
    meetingRenderCounter();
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

  // ---- Annotations ---------------------------------------------------------
  // One annotation per element, committee and piece. The grid's vocabulary
  // (columns and allowed values) comes from ontoviewer.meeting; it is French
  // because it is data bound for the capture grid, whatever the interface says.
  const meetingGrid = meetingData.captureGrid || {
    columns: [], statuses: [], judgements: [], types: [], severities: [], delimiter: ";"
  };
  const MEETING_JUDGEMENT_COLORS = ["#16a34a", "#f59e0b", "#dc2626"];
  let meetingAnnotations = [];
  let meetingStorageWarning = false;
  const meetingManualContext = { committee: "", piece: "" };
  let meetingDialogTarget = null;
  let meetingDialogJudgement = "";

  // Child -> parent as laid out in the family tree, to name a tree connector.
  const meetingTreeParentOf = {};
  network.body.data.nodes.forEach((node) => {
    (Array.isArray(node.treeChildren) ? node.treeChildren : []).forEach((childId) => {
      meetingTreeParentOf[childId] = node.id;
    });
  });

  function meetingJudgementColor(judgement) {
    const index = meetingGrid.judgements.indexOf(judgement);
    return MEETING_JUDGEMENT_COLORS[index] || "#64748b";
  }

  function meetingStorageKey() {
    return "ontoviewer-annotations:" + (meetingData.storageKey || "default");
  }

  function meetingLoadAnnotations() {
    try {
      const raw = window.localStorage.getItem(meetingStorageKey());
      const parsed = raw ? JSON.parse(raw) : [];
      if (Array.isArray(parsed)) {
        meetingAnnotations = parsed.filter((item) => item && typeof item === "object" && item.targetKey && item.id);
      }
    } catch (error) {
      // No storage (private mode, blocked, corrupt entry): work in memory.
      meetingStorageWarning = true;
    }
  }

  function meetingSaveAnnotations() {
    try {
      window.localStorage.setItem(meetingStorageKey(), JSON.stringify(meetingAnnotations));
      meetingStorageWarning = false;
    } catch (error) {
      // Keep going in memory; the counter tells the presenter to export.
      meetingStorageWarning = true;
    }
  }

  function meetingContext() {
    const view = meetingViews[meetingCurrentViewIndex] || {};
    return {
      committee: view.committee || meetingManualContext.committee,
      piece: view.piece || meetingManualContext.piece
    };
  }

  function meetingIdPrefix(committee) {
    const initial = String(committee || "").normalize("NFD").trim().charAt(0).toUpperCase();
    return initial >= "A" && initial <= "Z" ? initial : "X";
  }

  function meetingNextAnnotationId(committee) {
    const prefix = meetingIdPrefix(committee);
    let highest = 0;
    meetingAnnotations.forEach((annotation) => {
      const match = /^([A-Z])-(\d+)$/.exec(annotation.id || "");
      if (match && match[1] === prefix) { highest = Math.max(highest, Number(match[2])); }
    });
    const next = highest + 1;
    return prefix + "-" + (next < 10 ? "0" + next : String(next));
  }

  function meetingClassNamesOf(nodeId) {
    const node = network.body.data.nodes.get(nodeId);
    if (!node) { return []; }
    if (node.isIndividualNode) {
      return (node.instanceTypes || []).map((typeId) => {
        const typeNode = network.body.data.nodes.get(typeId);
        return typeNode ? (typeNode.rawLabel || typeNode.humanLabel || typeId) : typeId;
      });
    }
    return [node.rawLabel || node.humanLabel || nodeId];
  }

  function meetingHumanLabelOf(nodeId) {
    const node = network.body.data.nodes.get(nodeId);
    if (!node) { return nodeId; }
    return node.humanLabel || node.rawLabel || String(node.label || nodeId).replace(/\n/g, " ");
  }

  function meetingNodeTarget(nodeId) {
    const node = network.body.data.nodes.get(nodeId);
    if (!node || !node.isClassNode) { return null; }
    return {
      kind: "node",
      key: node.id,
      element: meetingHumanLabelOf(node.id),
      classes: meetingClassNamesOf(node.id),
      proposed: Boolean(node.isGhostNode)
    };
  }

  // The relation an edge stands for: { from, to, name, label }, or null when
  // the edge is plumbing (layout springs, module membership, imports...).
  function meetingEdgeSemantics(edge) {
    if (!edge) { return null; }
    if (edge.treeOnly) {
      if (edge.treeSemanticType === "property") {
        if (!edge.semanticFrom || !edge.semanticTo) { return null; }
        return { from: edge.semanticFrom, to: edge.semanticTo, name: edge.treePropertyKey, label: null };
      }
      if (edge.treeSemanticType !== "subclass") { return null; }
      const targets = Array.isArray(edge.treeHighlightTargets) ? edge.treeHighlightTargets : [];
      if (targets.length !== 1) { return null; }
      const child = network.body.data.nodes.get(targets[0]);
      const parentId = meetingTreeParentOf[targets[0]];
      const parent = parentId ? network.body.data.nodes.get(parentId) : null;
      if (!child || !parent || !parent.isClassNode) { return null; }
      return child.isIndividualNode
        ? { from: child.id, to: parent.id, name: "rdf:type", label: "instance de" }
        : { from: child.id, to: parent.id, name: "subClassOf", label: "sous-classe de" };
    }
    const from = edge.semanticFrom || edge.from;
    const to = edge.semanticTo || edge.to;
    if (edge.edgeType === "subclass") { return { from: from, to: to, name: "subClassOf", label: "sous-classe de" }; }
    if (edge.edgeType === "instance-type") { return { from: from, to: to, name: "rdf:type", label: "instance de" }; }
    if (edge.edgeType === "property" || edge.edgeType === "instance-property") {
      return { from: from, to: to, name: edge.rawLabel || edge.humanLabel || "", label: edge.humanLabel || edge.rawLabel };
    }
    return null;
  }

  function meetingEdgeKey(semantics) {
    return "edge|" + semantics.from + "|" + semantics.name + "|" + semantics.to;
  }

  function meetingEdgeTarget(edge) {
    const semantics = meetingEdgeSemantics(edge);
    if (!semantics) { return null; }
    const label = semantics.label
      || (meetingProperties[semantics.name] ? meetingProperties[semantics.name].label : semantics.name);
    const classes = [];
    meetingClassNamesOf(semantics.from).concat(meetingClassNamesOf(semantics.to)).forEach((name) => {
      if (classes.indexOf(name) < 0) { classes.push(name); }
    });
    return {
      kind: "edge",
      key: meetingEdgeKey(semantics),
      element: meetingHumanLabelOf(semantics.from) + " \u2014 " + label + " \u2192 " + meetingHumanLabelOf(semantics.to),
      classes: classes,
      proposed: false
    };
  }

  function meetingFindAnnotation(targetKey, committee, piece) {
    for (let i = 0; i < meetingAnnotations.length; i++) {
      const annotation = meetingAnnotations[i];
      if (annotation.targetKey === targetKey && annotation.committee === committee && annotation.piece === piece) {
        return annotation;
      }
    }
    return null;
  }

  // Annotations shown as dots right now: those of the current committee and
  // piece, or all of them when the view names neither.
  function meetingAnnotationsInContext() {
    const context = meetingContext();
    return meetingAnnotations.filter((annotation) => {
      return (!context.committee || annotation.committee === context.committee)
        && (!context.piece || annotation.piece === context.piece);
    });
  }

  // targetKey -> the most severe judgement recorded for it in this context.
  function meetingBadgeJudgements() {
    const badges = {};
    meetingAnnotationsInContext().forEach((annotation) => {
      const current = badges[annotation.targetKey];
      if (current === undefined
          || meetingGrid.judgements.indexOf(annotation.judgement) > meetingGrid.judgements.indexOf(current)) {
        badges[annotation.targetKey] = annotation.judgement;
      }
    });
    return badges;
  }

  function meetingDrawBadge(ctx, x, y, radius, judgement) {
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fillStyle = meetingJudgementColor(judgement);
    ctx.fill();
    ctx.lineWidth = radius * 0.28;
    ctx.strokeStyle = "#ffffff";
    ctx.stroke();
  }

  // Positions of the dots, in network coordinates; shared by the canvas
  // drawing and the SVG export.
  function meetingBadgePositions() {
    const positions = [];
    if (viewMode === "mandala") { return positions; }
    const badges = meetingBadgeJudgements();
    const keys = Object.keys(badges);
    if (keys.length === 0) { return positions; }
    const nodesDs = network.body.data.nodes;
    const shown = function(nodeId) {
      const node = nodesDs.get(nodeId);
      return Boolean(node) && !node.hidden && !collapsedOntologyGroups.has(node.ontologyGroup);
    };
    let edgeBadges = 0;
    keys.forEach((key) => {
      if (key.indexOf("edge|") === 0) { edgeBadges += 1; return; }
      if (!shown(key)) { return; }
      const node = nodesDs.get(key);
      if (viewMode === "graph") {
        // Dots and diamonds carry their label underneath, so the bounding box
        // is much wider than the shape: anchor the badge on the shape itself.
        const centre = network.getPositions([key])[key];
        const size = Number(node.size) || 16;
        if (centre) { positions.push({ x: centre.x + size * 0.8, y: centre.y - size * 0.8, judgement: badges[key] }); }
        return;
      }
      const box = network.getBoundingBox(key);
      if (box) { positions.push({ x: box.right, y: box.top, judgement: badges[key] }); }
    });
    if (edgeBadges > 0) {
      const done = {};
      network.body.data.edges.forEach((edge) => {
        if (edge.hidden) { return; }
        const semantics = meetingEdgeSemantics(edge);
        if (!semantics) { return; }
        const key = meetingEdgeKey(semantics);
        if (badges[key] === undefined || done[key]) { return; }
        if (!edge.treeOnly && !(shown(edge.from) && shown(edge.to))) { return; }
        // In the family tree a relation is several segments; prefer the one
        // carrying the label, which sits mid-way.
        if (edge.treeOnly && edge.treeSemanticType === "property" && !edge.label) { return; }
        const ends = network.getPositions([edge.from, edge.to]);
        if (!ends[edge.from] || !ends[edge.to]) { return; }
        done[key] = true;
        positions.push({
          x: (ends[edge.from].x + ends[edge.to].x) / 2,
          y: (ends[edge.from].y + ends[edge.to].y) / 2,
          judgement: badges[key]
        });
      });
    }
    return positions;
  }

  function meetingBadgeRadius() {
    return (meetingMode ? 11 : 8) / Math.max(network.getScale(), 0.05);
  }

  function meetingDrawBadges(ctx) {
    const positions = meetingBadgePositions();
    if (positions.length === 0) { return; }
    const radius = meetingBadgeRadius();
    positions.forEach((position) => {
      meetingDrawBadge(ctx, position.x, position.y, radius, position.judgement);
    });
  }

  function meetingCounts(annotations) {
    const counts = meetingGrid.judgements.map(() => 0);
    annotations.forEach((annotation) => {
      const index = meetingGrid.judgements.indexOf(annotation.judgement);
      if (index >= 0) { counts[index] += 1; }
    });
    return counts;
  }

  // Provisional D2 score: 5 x (J + 0.5 A) / (J + A + F).
  function meetingD2Score(counts) {
    const total = counts[0] + counts[1] + counts[2];
    if (total === 0) { return null; }
    return 5 * (counts[0] + 0.5 * counts[1]) / total;
  }

  function meetingFormatScore(score) {
    if (score === null) { return "\u2013"; }
    const text = score.toFixed(1);
    return meetingMode ? text.replace(".", ",") : text;
  }

  function meetingRenderCounter() {
    let counter = document.getElementById("ontoviewer-annotation-counter");
    if (!counter) {
      counter = document.createElement("div");
      counter.id = "ontoviewer-annotation-counter";
      document.body.appendChild(counter);
    }
    // The session being scored is the current committee's, across its pieces.
    const committee = meetingContext().committee;
    const scope = committee
      ? meetingAnnotations.filter((annotation) => annotation.committee === committee)
      : meetingAnnotations;
    const counts = meetingCounts(scope);
    const shown = meetingAnnotations.length > 0 || meetingMode;
    counter.classList.toggle("is-shown", shown);
    if (!shown) { return; }
    const parts = meetingGrid.judgements.map((judgement, index) => {
      return "<span title=\"" + meetingEscape(judgement) + "\"><span class=\"ontoviewer-dot\" style=\"background:"
        + meetingJudgementColor(judgement) + "\"></span>" + meetingEscape(judgement) + " <b>" + counts[index] + "</b></span>";
    });
    counter.innerHTML = "<span>" + meetingEscape(committee || meetingText("Session", "Session")) + "</span>"
      + parts.join("")
      + "<span title=\"5 \u00d7 (J + 0,5 A) / (J + A + F)\">" + meetingText("provisional D2", "D2 provisoire")
      + " <b>" + meetingFormatScore(meetingD2Score(counts)) + " / 5</b></span>"
      + (meetingStorageWarning
          ? "<span style=\"color:#dc2626\" title=\"" + meetingText(
              "The browser refused to store the annotations: export the CSV before closing this page.",
              "Le navigateur a refusé d'enregistrer les annotations : exportez le CSV avant de fermer la page.")
            + "\">\u26a0 " + meetingText("not saved", "non enregistré") + "</span>"
          : "")
      + "<button type=\"button\" onclick=\"window.ontoviewerExportAnnotations()\">CSV</button>";
  }

  function meetingAnnotationsChanged() {
    meetingSaveAnnotations();
    meetingRenderCounter();
    meetingRenderPanel();
    if (viewMode === "mandala") { rebuildMandalaIfActive(); } else { network.redraw(); }
  }

  // ---- Annotation dialog ----
  function meetingOptionsHtml(values, selected, allowEmpty) {
    const options = allowEmpty ? ["<option value=\"\"" + (selected ? "" : " selected") + ">\u2014</option>"] : [];
    values.forEach((value) => {
      options.push("<option value=\"" + meetingEscape(value) + "\"" + (value === selected ? " selected" : "") + ">"
        + meetingEscape(value) + "</option>");
    });
    return options.join("");
  }

  function meetingDialogElement() {
    let backdrop = document.getElementById("ontoviewer-annotation-backdrop");
    if (backdrop) { return backdrop; }
    backdrop = document.createElement("div");
    backdrop.id = "ontoviewer-annotation-backdrop";
    backdrop.innerHTML = "<div id=\"ontoviewer-annotation-dialog\" role=\"dialog\" aria-modal=\"true\"></div>";
    backdrop.addEventListener("mousedown", function(event) {
      if (event.target === backdrop) { meetingCloseDialog(); }
    });
    backdrop.addEventListener("keydown", function(event) {
      if (event.key === "Escape") {
        meetingCloseDialog();
      } else if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
        meetingSaveDialog();
      }
      // Nothing typed in the dialog may reach the graph's keyboard shortcuts.
      event.stopPropagation();
    });
    backdrop.addEventListener("contextmenu", function(event) { event.preventDefault(); });
    document.body.appendChild(backdrop);
    return backdrop;
  }

  function meetingDialogIsOpen() {
    const backdrop = document.getElementById("ontoviewer-annotation-backdrop");
    return Boolean(backdrop) && backdrop.classList.contains("is-open");
  }

  function meetingSelectDialogJudgement(judgement) {
    meetingDialogJudgement = judgement;
    document.querySelectorAll(".ontoviewer-annotation-judgements button").forEach((button) => {
      const selected = button.getAttribute("data-judgement") === judgement;
      button.classList.toggle("is-selected", selected);
      button.style.background = selected ? meetingJudgementColor(judgement) : "";
      button.style.borderColor = meetingJudgementColor(button.getAttribute("data-judgement"));
    });
  }

  function meetingOpenDialog(target) {
    if (!target) { return false; }
    const context = meetingContext();
    const existing = meetingFindAnnotation(target.key, context.committee, context.piece);
    meetingDialogTarget = target;
    const backdrop = meetingDialogElement();
    const dialog = backdrop.firstChild;
    const judgementButtons = meetingGrid.judgements.map((judgement) => {
      return "<button type=\"button\" data-judgement=\"" + meetingEscape(judgement) + "\""
        + " onclick=\"window.ontoviewerPickJudgement('" + encodeURIComponent(judgement) + "')\">"
        + meetingEscape(judgement) + "</button>";
    }).join("");
    dialog.innerHTML = "<h2>" + meetingEscape(target.element) + "</h2>"
      + "<p class=\"ontoviewer-annotation-sub\">" + (existing ? meetingEscape(existing.id) + " \u00b7 " : "")
      + meetingText("OntoGDT class(es): ", "Classe(s) OntoGDT : ") + meetingEscape(target.classes.join(", "))
      + (target.proposed ? " \u00b7 " + meetingText("proposed class", "classe proposée") : "") + "</p>"
      + "<div class=\"ontoviewer-annotation-grid\">"
      + "<div><label for=\"ontoviewer-annotation-committee\">" + meetingText("Committee", "Comité") + "</label>"
      + "<input type=\"text\" id=\"ontoviewer-annotation-committee\" list=\"ontoviewer-annotation-committees\" value=\""
      + meetingEscape(existing ? existing.committee : context.committee) + "\" />"
      + "<datalist id=\"ontoviewer-annotation-committees\"><option value=\"Conception\"></option>"
      + "<option value=\"Fabrication\"></option><option value=\"Métrologie\"></option></datalist></div>"
      + "<div><label for=\"ontoviewer-annotation-piece\">" + meetingText("Piece", "Pièce") + "</label>"
      + "<input type=\"text\" id=\"ontoviewer-annotation-piece\" value=\""
      + meetingEscape(existing ? existing.piece : context.piece) + "\" /></div></div>"
      + "<label>" + meetingText("Judgement: is what is shown correct? (required)", "Jugement : ce qui est montré est-il juste ? (obligatoire)") + "</label>"
      + "<div class=\"ontoviewer-annotation-judgements\">" + judgementButtons + "</div>"
      + "<div class=\"ontoviewer-annotation-grid\">"
      + "<div><label for=\"ontoviewer-annotation-type\">" + meetingText("Type (required)", "Type (obligatoire)") + "</label>"
      + "<select id=\"ontoviewer-annotation-type\">"
      + meetingOptionsHtml(meetingGrid.types, existing ? existing.type : meetingGrid.types[0], false) + "</select></div>"
      + "<div><label for=\"ontoviewer-annotation-status\">" + meetingText("Status: can OntoGDT express it?", "Statut : OntoGDT permet-elle de l'exprimer ?") + "</label>"
      + "<select id=\"ontoviewer-annotation-status\">"
      + meetingOptionsHtml(meetingGrid.statuses,
          existing ? existing.status : (target.proposed ? meetingGrid.statuses[meetingGrid.statuses.length - 1] : meetingGrid.statuses[0]),
          true)
      + "</select></div></div>"
      + "<label for=\"ontoviewer-annotation-severity\">" + meetingText("Severity (optional)", "Gravité (facultatif)") + "</label>"
      + "<select id=\"ontoviewer-annotation-severity\">"
      + meetingOptionsHtml(meetingGrid.severities, existing ? existing.severity : "", true) + "</select>"
      + "<label for=\"ontoviewer-annotation-description\">" + meetingText("Comment, in the expert's words (optional)", "Commentaire, avec les mots de l'expert (facultatif)") + "</label>"
      + "<textarea id=\"ontoviewer-annotation-description\">" + meetingEscape(existing ? existing.description : "") + "</textarea>"
      + "<div class=\"ontoviewer-annotation-error\" id=\"ontoviewer-annotation-error\"></div>"
      + "<div class=\"ontoviewer-annotation-actions\">"
      + "<button type=\"button\" class=\"is-primary\" onclick=\"window.ontoviewerSaveAnnotation()\">"
      + meetingText("Save (Ctrl+Enter)", "Enregistrer (Ctrl+Entrée)") + "</button>"
      + "<button type=\"button\" onclick=\"window.ontoviewerCloseAnnotation()\">" + meetingText("Cancel (Esc)", "Annuler (Échap)") + "</button>"
      + (target.kind === "node"
          ? "<button type=\"button\" onclick=\"window.ontoviewerHighlightAnnotationTarget()\">"
            + (meetingFocusSeeds.indexOf(target.key) >= 0 ? meetingText("Remove highlight", "Ne plus mettre en évidence")
                                                           : meetingText("Highlight", "Mettre en évidence")) + "</button>"
          : "")
      + (existing
          ? "<button type=\"button\" class=\"is-danger\" onclick=\"window.ontoviewerDeleteAnnotation()\">"
            + meetingText("Delete", "Supprimer") + "</button>"
          : "")
      + "</div>";
    backdrop.classList.add("is-open");
    meetingSelectDialogJudgement(existing ? existing.judgement : "");
    const firstButton = dialog.querySelector(".ontoviewer-annotation-judgements button");
    if (firstButton) { firstButton.focus(); }
    return true;
  }

  function meetingCloseDialog() {
    const backdrop = document.getElementById("ontoviewer-annotation-backdrop");
    if (backdrop) { backdrop.classList.remove("is-open"); }
    meetingDialogTarget = null;
  }

  // Create or update the annotation of `target` in the given context.
  // Returns the annotation, or an error string.
  function meetingStoreAnnotation(target, fields) {
    if (meetingGrid.judgements.indexOf(fields.judgement) < 0) {
      return meetingText("Pick a judgement: ", "Choisissez un jugement : ") + meetingGrid.judgements.join(" / ");
    }
    if (meetingGrid.types.indexOf(fields.type) < 0) {
      return meetingText("Pick a type: ", "Choisissez un type : ") + meetingGrid.types.join(" / ");
    }
    const committee = String(fields.committee || "").trim();
    const piece = String(fields.piece || "").trim();
    const context = meetingContext();
    let annotation = meetingFindAnnotation(target.key, context.committee, context.piece)
      || meetingFindAnnotation(target.key, committee, piece);
    if (!annotation) {
      annotation = { id: meetingNextAnnotationId(committee), targetKey: target.key, createdAt: new Date().toISOString() };
      meetingAnnotations.push(annotation);
    } else if (meetingIdPrefix(committee) !== annotation.id.charAt(0)) {
      // Moved to another committee: it joins that committee's numbering.
      annotation.id = "";
      annotation.id = meetingNextAnnotationId(committee);
    }
    annotation.targetKind = target.kind;
    annotation.committee = committee;
    annotation.piece = piece;
    annotation.element = target.element;
    annotation.classes = target.classes.slice();
    annotation.status = meetingGrid.statuses.indexOf(fields.status) >= 0 ? fields.status : "";
    annotation.judgement = fields.judgement;
    annotation.type = fields.type;
    annotation.description = String(fields.description || "").trim();
    annotation.severity = meetingGrid.severities.indexOf(fields.severity) >= 0 ? fields.severity : "";
    annotation.updatedAt = new Date().toISOString();
    // Without a saved view, remember the context typed by hand for the next one.
    meetingManualContext.committee = committee;
    meetingManualContext.piece = piece;
    meetingAnnotationsChanged();
    return annotation;
  }

  function meetingSaveDialog() {
    if (!meetingDialogTarget) { return; }
    const value = function(id) {
      const element = document.getElementById(id);
      return element ? element.value : "";
    };
    const result = meetingStoreAnnotation(meetingDialogTarget, {
      committee: value("ontoviewer-annotation-committee"),
      piece: value("ontoviewer-annotation-piece"),
      judgement: meetingDialogJudgement,
      type: value("ontoviewer-annotation-type"),
      status: value("ontoviewer-annotation-status"),
      severity: value("ontoviewer-annotation-severity"),
      description: value("ontoviewer-annotation-description")
    });
    if (typeof result === "string") {
      const error = document.getElementById("ontoviewer-annotation-error");
      if (error) { error.textContent = result; }
      return;
    }
    meetingCloseDialog();
  }

  function meetingDeleteDialogAnnotation() {
    if (!meetingDialogTarget) { return; }
    const context = meetingContext();
    const existing = meetingFindAnnotation(meetingDialogTarget.key, context.committee, context.piece);
    if (existing) {
      meetingAnnotations.splice(meetingAnnotations.indexOf(existing), 1);
      meetingAnnotationsChanged();
    }
    meetingCloseDialog();
  }

  // ---- CSV export (mirrors ontoviewer.meeting.capture_grid_csv) ----
  function meetingCsvCell(value) {
    let text = value === undefined || value === null ? "" : String(value);
    // A leading =, +, - or @ would make a spreadsheet read the cell as a formula.
    if (/^[=+\-@]/.test(text)) { text = " " + text; }
    if (text.indexOf(meetingGrid.delimiter) >= 0 || /["\r\n]/.test(text)) {
      text = "\"" + text.replace(/"/g, "\"\"") + "\"";
    }
    return text;
  }

  function meetingAnnotationsCsv() {
    const lines = [meetingGrid.columns.map(meetingCsvCell).join(meetingGrid.delimiter)];
    meetingAnnotations.forEach((annotation) => {
      lines.push([
        annotation.id,
        annotation.committee,
        annotation.piece,
        annotation.element,
        (annotation.classes || []).join(", "),
        annotation.status,
        annotation.judgement,
        annotation.type,
        annotation.description,
        annotation.severity,
        ""
      ].map(meetingCsvCell).join(meetingGrid.delimiter));
    });
    return lines.join("\r\n") + "\r\n";
  }

  function meetingFileSlug(text) {
    return String(text || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "")
      .replace(/[^A-Za-z0-9]+/g, "-").replace(/^-+|-+$/g, "").toLowerCase();
  }

  function meetingDownload(filename, blob) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.setTimeout(function() { URL.revokeObjectURL(url); }, 1000);
  }

  function meetingExportAnnotations() {
    const committee = meetingFileSlug(meetingContext().committee) || "session";
    const day = new Date().toISOString().slice(0, 10);
    // UTF-8 with a byte-order mark, so Excel in French opens it directly.
    meetingDownload("grille-capture_" + committee + "_" + day + ".csv",
      new Blob(["\ufeff" + meetingAnnotationsCsv()], { type: "text/csv;charset=utf-8" }));
  }

  function meetingAnnotationsPanelHtml() {
    const counts = meetingCounts(meetingAnnotations);
    const legend = meetingGrid.judgements.map((judgement, index) => {
      return "<span><span class=\"ontoviewer-dot\" style=\"background:" + meetingJudgementColor(judgement) + "\"></span>"
        + meetingEscape(judgement) + " " + counts[index] + "</span>";
    }).join("");
    return "<hr /><div class=\"ontoviewer-legend-title\">" + meetingText("Annotations", "Annotations") + "</div>"
      + "<div class=\"ontoviewer-legend-hint\">"
      + meetingText("Right-click a node or an edge to record the committee's judgement.",
                    "Clic droit sur un nœud ou une arête pour consigner le jugement du comité.") + "</div>"
      + "<div class=\"ontoviewer-meeting-row\">" + legend + "</div>"
      + "<div class=\"ontoviewer-meeting-row\">"
      + "<button type=\"button\" onclick=\"window.ontoviewerExportAnnotations()\""
      + (meetingAnnotations.length === 0 ? " disabled" : "") + ">"
      + meetingText("Export capture grid (CSV)", "Exporter la grille de capture (CSV)") + "</button>"
      + "<button type=\"button\" onclick=\"window.ontoviewerClearAnnotations()\""
      + (meetingAnnotations.length === 0 ? " disabled" : "") + ">"
      + meetingText("Delete all", "Tout effacer") + "</button></div>";
  }

  function meetingHandleContextMenu(params) {
    if (!params || !params.pointer) { return; }
    const nodeId = network.getNodeAt(params.pointer.DOM);
    let target = nodeId !== undefined ? meetingNodeTarget(nodeId) : null;
    if (!target && nodeId === undefined) {
      const edgeId = network.getEdgeAt(params.pointer.DOM);
      if (edgeId !== undefined) { target = meetingEdgeTarget(network.body.data.edges.get(edgeId)); }
    }
    if (!target) { return; }
    if (params.event && params.event.preventDefault) { params.event.preventDefault(); }
    meetingOpenDialog(target);
  }

  function meetingBindMandalaContextMenu(state) {
    if (state.meetingContextMenuBound) { return; }
    state.meetingContextMenuBound = true;
    state.renderer.domElement.addEventListener("contextmenu", function(event) {
      const rect = state.renderer.domElement.getBoundingClientRect();
      state.pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
      state.pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
      state.raycaster.setFromCamera(state.pointer, state.camera);
      const hits = state.raycaster.intersectObjects(state.pickables, false);
      if (hits.length === 0) { return; }
      const target = meetingNodeTarget(hits[0].object.userData.node.id);
      if (!target) { return; }
      event.preventDefault();
      meetingOpenDialog(target);
    });
  }

  window.ontoviewerPickJudgement = function(encodedJudgement) {
    meetingSelectDialogJudgement(decodeURIComponent(encodedJudgement));
  };
  window.ontoviewerSaveAnnotation = function() { meetingSaveDialog(); };
  window.ontoviewerCloseAnnotation = function() { meetingCloseDialog(); };
  window.ontoviewerDeleteAnnotation = function() { meetingDeleteDialogAnnotation(); };
  window.ontoviewerExportAnnotations = function() { meetingExportAnnotations(); };
  window.ontoviewerHighlightAnnotationTarget = function() {
    if (!meetingDialogTarget || meetingDialogTarget.kind !== "node") { return; }
    const nodeId = meetingDialogTarget.key;
    meetingCloseDialog();
    meetingToggleFocusSeed(nodeId);
  };
  window.ontoviewerClearAnnotations = function() {
    if (meetingAnnotations.length === 0) { return; }
    const question = meetingText(
      "Delete all " + meetingAnnotations.length + " annotations? Export the CSV first if you need them.",
      "Effacer les " + meetingAnnotations.length + " annotations ? Exportez d'abord le CSV si vous en avez besoin.");
    if (!window.confirm(question)) { return; }
    meetingAnnotations = [];
    meetingAnnotationsChanged();
  };

  // ---- Export of the current view -------------------------------------------
  function meetingExportBaseName() {
    const view = meetingViews[meetingCurrentViewIndex];
    const modeNames = { graph: "graphe", tree: "arbre", mandala: "mandala" };
    const parts = ["ontoviewer"];
    if (view) { parts.push(meetingFileSlug(view.name)); }
    parts.push(modeNames[viewMode] || viewMode);
    return parts.filter(Boolean).join("_");
  }

  function meetingBackgroundColor() {
    return themeMode === "dark" ? "#0f172a" : "#f8fafc";
  }

  // PNG of exactly what is on screen. The vis canvas is transparent and the
  // WebGL canvas is cleared after each frame, so both are copied onto an
  // opaque canvas first.
  function meetingExportPng() {
    let source;
    if (viewMode === "mandala") {
      if (!mandala) { return false; }
      mandala.renderer.render(mandala.scene, mandala.camera);
      source = mandala.renderer.domElement;
    } else {
      source = network.canvas.frame.canvas;
    }
    const output = document.createElement("canvas");
    output.width = source.width;
    output.height = source.height;
    const ctx = output.getContext("2d");
    ctx.fillStyle = meetingBackgroundColor();
    ctx.fillRect(0, 0, output.width, output.height);
    ctx.drawImage(source, 0, 0);
    const filename = meetingExportBaseName() + ".png";
    output.toBlob(function(blob) {
      if (blob) { meetingDownload(filename, blob); }
    }, "image/png");
    return true;
  }

  function meetingXml(text) {
    return String(text === undefined || text === null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function meetingSvgNumber(value) {
    return String(Math.round(value * 100) / 100);
  }

  function meetingSvgPaint(color, fallback) {
    if (!color || color === "rgba(0,0,0,0)" || color === "rgba(0, 0, 0, 0)") { return fallback || "none"; }
    return color;
  }

  function meetingSvgText(lines, x, y, font, anchorMiddle) {
    const size = Number(font && font.size) || 14;
    const color = font && font.color;
    if (!color || /rgba\(0, ?0, ?0, ?0\)/.test(color)) { return ""; }
    const halo = font && Number(font.strokeWidth) > 0
      ? " stroke=\"" + meetingXml(font.strokeColor || "#ffffff") + "\" stroke-width=\"" + font.strokeWidth
        + "\" paint-order=\"stroke\" stroke-linejoin=\"round\""
      : "";
    const spans = lines.map((line, index) => {
      return "<tspan x=\"" + meetingSvgNumber(x) + "\" dy=\"" + (index === 0 ? 0 : meetingSvgNumber(size * 1.15)) + "\">"
        + meetingXml(line) + "</tspan>";
    }).join("");
    return "<text x=\"" + meetingSvgNumber(x) + "\" y=\"" + meetingSvgNumber(y) + "\" font-size=\"" + size
      + "\" fill=\"" + meetingXml(color) + "\"" + halo + (anchorMiddle ? " text-anchor=\"middle\"" : "")
      + " dominant-baseline=\"central\">" + spans + "</text>";
  }

  // SVG of the current 2D view, rebuilt from the positions and styles
  // vis-network is drawing with. It follows the canvas closely (same layout,
  // colours, dashes, dimming and labels) without being a pixel copy of it.
  function meetingBuildSvg() {
    const frame = network.canvas.frame;
    const width = frame.clientWidth || 1;
    const height = frame.clientHeight || 1;
    const scale = network.getScale();
    const centre = network.getViewPosition();
    const ctx = network.canvas.getContext();
    const parts = [];
    const data = network.body.data.nodes;
    const visibleNode = function(node) {
      return Boolean(node) && !node.options.hidden;
    };

    network.body.edgeIndices.forEach((edgeId) => {
      const edge = network.body.edges[edgeId];
      if (!edge || edge.options.hidden || !visibleNode(edge.from) || !visibleNode(edge.to)) { return; }
      const colour = edge.options.color || {};
      const stroke = meetingSvgPaint(colour.color, "#848484");
      const opacity = colour.opacity === undefined ? 1 : colour.opacity;
      const lineWidth = Number(edge.options.width) || 1;
      const from = { x: edge.from.x, y: edge.from.y };
      const to = { x: edge.to.x, y: edge.to.y };
      let via = null;
      try {
        const candidate = edge.edgeType && typeof edge.edgeType.getViaNode === "function" ? edge.edgeType.getViaNode() : null;
        if (candidate && typeof candidate.x === "number" && typeof candidate.y === "number") { via = candidate; }
      } catch (error) {
        via = null;
      }
      const arrow = Boolean(edge.options.arrows && edge.options.arrows.to && edge.options.arrows.to.enabled);
      const tail = via || from;
      const length = Math.hypot(to.x - tail.x, to.y - tail.y) || 1;
      const ux = (to.x - tail.x) / length;
      const uy = (to.y - tail.y) / length;
      let border = 0;
      if (arrow) {
        try {
          border = edge.to.distanceToBorder(ctx, Math.atan2(to.y - tail.y, to.x - tail.x) + Math.PI) || 0;
        } catch (error) {
          border = Number(edge.to.options.size) || 10;
        }
      }
      const tip = { x: to.x - ux * border, y: to.y - uy * border };
      const arrowLength = arrow ? 10 + 2 * lineWidth : 0;
      const end = { x: tip.x - ux * arrowLength * 0.9, y: tip.y - uy * arrowLength * 0.9 };
      const dashes = edge.options.dashes;
      const dashAttr = Array.isArray(dashes) ? " stroke-dasharray=\"" + dashes.join(" ") + "\""
        : (dashes ? " stroke-dasharray=\"5 5\"" : "");
      const path = via
        ? "M " + meetingSvgNumber(from.x) + " " + meetingSvgNumber(from.y) + " Q " + meetingSvgNumber(via.x) + " "
          + meetingSvgNumber(via.y) + " " + meetingSvgNumber(end.x) + " " + meetingSvgNumber(end.y)
        : "M " + meetingSvgNumber(from.x) + " " + meetingSvgNumber(from.y) + " L " + meetingSvgNumber(end.x) + " " + meetingSvgNumber(end.y);
      let markup = "<g opacity=\"" + opacity + "\"><path d=\"" + path + "\" fill=\"none\" stroke=\"" + meetingXml(stroke)
        + "\" stroke-width=\"" + lineWidth + "\"" + dashAttr + " />";
      if (arrow) {
        const half = arrowLength * 0.38;
        const base = { x: tip.x - ux * arrowLength, y: tip.y - uy * arrowLength };
        markup += "<polygon points=\"" + [
          [tip.x, tip.y], [base.x - uy * half, base.y + ux * half], [base.x + uy * half, base.y - ux * half]
        ].map((point) => meetingSvgNumber(point[0]) + "," + meetingSvgNumber(point[1])).join(" ")
          + "\" fill=\"" + meetingXml(stroke) + "\" />";
      }
      markup += "</g>";
      const label = edge.options.label;
      if (label && String(label).trim()) {
        const middle = via
          ? { x: 0.25 * from.x + 0.5 * via.x + 0.25 * to.x, y: 0.25 * from.y + 0.5 * via.y + 0.25 * to.y }
          : { x: (from.x + to.x) / 2, y: (from.y + to.y) / 2 };
        markup += meetingSvgText(String(label).split("\n"), middle.x, middle.y, edge.options.font, true);
      }
      parts.push(markup);
    });

    network.body.nodeIndices.forEach((nodeId) => {
      const node = network.body.nodes[nodeId];
      if (!visibleNode(node)) { return; }
      const item = data.get(nodeId);
      if (item && item.isTreeHelperNode) { return; }
      const options = node.options;
      const colour = options.color || {};
      const fill = meetingSvgPaint(colour.background, "#97c2fc");
      const stroke = meetingSvgPaint(colour.border, "#2b7ce9");
      const borderWidth = Number(options.borderWidth) || 1;
      const opacity = options.opacity === undefined ? 1 : options.opacity;
      const borderDashes = options.shapeProperties && Array.isArray(options.shapeProperties.borderDashes)
        ? " stroke-dasharray=\"" + options.shapeProperties.borderDashes.join(" ") + "\"" : "";
      const paint = " fill=\"" + meetingXml(fill) + "\" stroke=\"" + meetingXml(stroke) + "\" stroke-width=\"" + borderWidth + "\"" + borderDashes;
      const size = Number(options.size) || 16;
      const lines = String(options.label === undefined ? "" : options.label).split("\n");
      const fontSize = Number(options.font && options.font.size) || 14;
      let shape;
      let labelY;
      if (options.shape === "box" || options.shape === "database") {
        const boxWidth = (node.shape && node.shape.width) || 120;
        const boxHeight = (node.shape && node.shape.height) || 36;
        const radius = options.shape === "database" ? Math.min(boxWidth, boxHeight) * 0.25
          : ((options.shapeProperties && Number(options.shapeProperties.borderRadius)) || 6);
        shape = "<rect x=\"" + meetingSvgNumber(node.x - boxWidth / 2) + "\" y=\"" + meetingSvgNumber(node.y - boxHeight / 2)
          + "\" width=\"" + meetingSvgNumber(boxWidth) + "\" height=\"" + meetingSvgNumber(boxHeight)
          + "\" rx=\"" + meetingSvgNumber(radius) + "\"" + paint + " />";
        labelY = node.y - (lines.length - 1) * fontSize * 1.15 / 2;
      } else if (options.shape === "diamond") {
        shape = "<polygon points=\"" + [
          [node.x, node.y - size], [node.x + size, node.y], [node.x, node.y + size], [node.x - size, node.y]
        ].map((point) => meetingSvgNumber(point[0]) + "," + meetingSvgNumber(point[1])).join(" ") + "\"" + paint + " />";
        labelY = node.y + size + fontSize * 0.9 + 4;
      } else {
        shape = "<circle cx=\"" + meetingSvgNumber(node.x) + "\" cy=\"" + meetingSvgNumber(node.y) + "\" r=\"" + size + "\"" + paint + " />";
        labelY = node.y + size + fontSize * 0.9 + 4;
      }
      parts.push("<g opacity=\"" + opacity + "\">" + shape + "</g>"
        + (lines.join("").trim() ? meetingSvgText(lines, node.x, labelY, options.font, true) : ""));
    });

    const badgeRadius = meetingBadgeRadius();
    meetingBadgePositions().forEach((badge) => {
      parts.push("<circle cx=\"" + meetingSvgNumber(badge.x) + "\" cy=\"" + meetingSvgNumber(badge.y) + "\" r=\""
        + meetingSvgNumber(badgeRadius) + "\" fill=\"" + meetingJudgementColor(badge.judgement)
        + "\" stroke=\"#ffffff\" stroke-width=\"" + meetingSvgNumber(badgeRadius * 0.28) + "\" />");
    });

    const view = meetingViews[meetingCurrentViewIndex];
    return "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
      + "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"" + width + "\" height=\"" + height
      + "\" viewBox=\"0 0 " + width + " " + height + "\" font-family=\"Arial, Helvetica, sans-serif\">\n"
      + "<title>" + meetingXml(view ? view.name : "OntoViewer") + "</title>\n"
      + "<rect width=\"100%\" height=\"100%\" fill=\"" + meetingBackgroundColor() + "\" />\n"
      + "<g transform=\"translate(" + meetingSvgNumber(width / 2) + " " + meetingSvgNumber(height / 2) + ") scale("
      + scale + ") translate(" + meetingSvgNumber(-centre.x) + " " + meetingSvgNumber(-centre.y) + ")\">\n"
      + parts.join("\n") + "\n</g>\n</svg>\n";
  }

  function meetingExportSvg() {
    if (viewMode === "mandala") { return false; }
    meetingDownload(meetingExportBaseName() + ".svg",
      new Blob([meetingBuildSvg()], { type: "image/svg+xml;charset=utf-8" }));
    return true;
  }

  function meetingExportPanelHtml() {
    return "<hr /><div class=\"ontoviewer-legend-title\">" + meetingText("Export this view", "Exporter cette vue") + "</div>"
      + "<div class=\"ontoviewer-meeting-row\">"
      + "<button type=\"button\" onclick=\"window.ontoviewerExportPng()\">" + meetingText("PNG image", "Image PNG") + "</button>"
      + "<button type=\"button\" id=\"ontoviewer-export-svg\" onclick=\"window.ontoviewerExportSvg()\""
      + (viewMode === "mandala" ? " disabled title=\"" + meetingText("SVG is available for the graph and family-tree views.",
                                                                    "Le SVG est disponible pour les vues graphe et arbre.") + "\"" : "")
      + ">" + meetingText("SVG drawing", "Dessin SVG") + "</button></div>";
  }

  window.ontoviewerExportPng = function() { meetingExportPng(); };
  window.ontoviewerExportSvg = function() { meetingExportSvg(); };

  function meetingTypingTarget(event) {
    const target = event.target;
    if (!target || !target.tagName) { return false; }
    const tag = target.tagName.toLowerCase();
    return tag === "input" || tag === "textarea" || tag === "select" || target.isContentEditable;
  }

  function meetingHandleKey(event) {
    if (meetingDialogIsOpen()) { return; }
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
    } else if (letter === "s") {
      meetingExportPng();
    } else if (letter === "h") {
      meetingTogglePanel();
    } else if (letter === "m") {
      meetingSetMode(!meetingMode);
    } else {
      handled = false;
    }
    if (handled) {
      // Handled keys stop here, before they reach the graph canvas: vis-network
      // would otherwise also zoom on PageUp/PageDown, which presentation
      // remotes send. (Its keyboard navigation is bound to the canvas, not the
      // window, for this reason and so that "-" or an arrow can be typed in a
      // text field.)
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
    openAnnotation: function(nodeId) { return meetingOpenDialog(meetingNodeTarget(nodeId)); },
    annotations: function() { return JSON.parse(JSON.stringify(meetingAnnotations)); },
    annotationsCsv: meetingAnnotationsCsv,
    buildSvg: meetingBuildSvg,
    exportBaseName: meetingExportBaseName,
    badgePositions: meetingBadgePositions,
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
    meetingLoadAnnotations();
    network.on("oncontext", meetingHandleContextMenu);
    network.on("afterDrawing", meetingDrawBadges);
    meetingRenderCounter();
    meetingRenderPanel();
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
