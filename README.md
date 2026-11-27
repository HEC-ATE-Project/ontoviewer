# OntoViewer

OntoViewer is an open-source Python tool to visualize ontology classes and relationships in an interactive graph.

Current MVP includes:
- Load a local OWL/RDF ontology file.
- Resolve `owl:imports` recursively (configurable max depth).
- Extract classes and class-to-class relations.
- Optionally attach classes to ontology anchor nodes.
- Render an interactive HTML graph with zoom/pan controls.
- Switch live between force-directed graph view, family-tree view, and a 3D layered mandala view.
- Stack meta-ontology classes, ontology classes, and instantiated individuals on three discs, sliced into user-chosen sectors.
- Color nodes by originating ontology.
- Collapse/expand ontology groups interactively.
- Show ontology import links as dashed edges labeled `imports`.
- Keep declared import nodes visible even when they cannot be loaded.
- Prefer human-readable labels from class/property annotations when available.
- Run a local web UI with file upload and in-browser graph preview.
- Show individuals in every view and load instance files on top of the ontology.
- Highlight a node's neighbourhood, filter relation edges by property, or keep only the "bridges" between modules.
- Run expert-committee sessions: meeting mode, saved views, in-session annotation with CSV export, proposed missing classes, PNG/SVG export (see [Mode comité](#mode-comité-meeting-mode)).
- Generate a self-contained HTML file that opens with no network access.

## Why this project?

Many ontology graph tools are hard to use or no longer maintained. OntoViewer aims to be:
- simple to install,
- easy to run on local ontology files,
- interactive enough to explore large imported ontology sets.

## Install

### Prerequisites
- Conda installed
  `Miniconda` is recommended, but `Anaconda`, `Mambaforge`, and similar Conda-compatible distributions also work.
- Git installed

### Recommended: Web UI install

This is the easiest way to use OntoViewer if you are not comfortable with the command line.

#### Linux / macOS

If `conda` is not recognized in your shell, run `conda init bash` or `conda init zsh` once, then reopen your terminal.

Do this once:

```bash
conda create -n ontoviewer python=3.12
conda activate ontoviewer
python -m pip install --upgrade pip
python -m pip install "ontoviewer[web] @ git+https://github.com/ylgrst/ontoviewer.git"
```

Then, whenever you want to use OntoViewer again:

```bash
conda activate ontoviewer
ontoviewer serve --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` in your browser.

#### Windows PowerShell

Open `Anaconda Prompt` or PowerShell with Conda initialized.

Quick checks:

```powershell
conda --version
python --version
```

If `conda` is not recognized in PowerShell but you do have Conda installed, run this once and then reopen PowerShell:

```powershell
conda init powershell
```

Do this once:

```powershell
conda create -n ontoviewer python=3.12
conda activate ontoviewer
python -m pip install --upgrade pip
python -m pip install "ontoviewer[web] @ git+https://github.com/ylgrst/ontoviewer.git"
```

Then, whenever you want to use OntoViewer again:

```powershell
conda activate ontoviewer
ontoviewer serve --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` in your browser.

### Command-line install

If you prefer generating an HTML graph from the terminal without the web UI:

#### Linux / macOS

If `conda` is not recognized in your shell, run `conda init bash` or `conda init zsh` once, then reopen your terminal.

```bash
conda create -n ontoviewer python=3.12
conda activate ontoviewer
python -m pip install --upgrade pip
python -m pip install "git+https://github.com/ylgrst/ontoviewer.git"
```

Then, whenever you want to use OntoViewer again:

```bash
conda activate ontoviewer
ontoviewer render /path/to/ontology.owl --output ontology_graph.html --max-depth 2
```

#### Windows PowerShell

Open `Anaconda Prompt` or PowerShell with Conda initialized.

Quick checks:

```powershell
conda --version
python --version
```

If `conda` is not recognized in PowerShell but you do have Conda installed, run this once and then reopen PowerShell:

```powershell
conda init powershell
```

```powershell
conda create -n ontoviewer python=3.12
conda activate ontoviewer
python -m pip install --upgrade pip
python -m pip install "git+https://github.com/ylgrst/ontoviewer.git"
```

Then, whenever you want to use OntoViewer again:

```powershell
conda activate ontoviewer
ontoviewer render C:\path\to\ontology.owl --output ontology_graph.html --max-depth 2
```

### Development install

If you want to work on the codebase itself:

#### Linux / macOS

```bash
git clone https://github.com/ylgrst/ontoviewer.git
cd ontoviewer
conda create -n ontoviewer python=3.12
conda activate ontoviewer
python -m pip install --upgrade pip
python -m pip install -e ".[dev,web]"
```

#### Windows PowerShell

```powershell
git clone https://github.com/ylgrst/ontoviewer.git
cd ontoviewer
conda create -n ontoviewer python=3.12
conda activate ontoviewer
python -m pip install --upgrade pip
python -m pip install -e ".[dev,web]"
```

### Updating an existing installation

If a new OntoViewer version is available, activate your Conda environment first:

```bash
conda activate ontoviewer
```

If you installed the Web UI version from GitHub:

```bash
python -m pip install --upgrade "ontoviewer[web] @ git+https://github.com/ylgrst/ontoviewer.git"
```

If you installed the CLI-only version from GitHub:

```bash
python -m pip install --upgrade "git+https://github.com/ylgrst/ontoviewer.git"
```

If you cloned the repository and installed it in editable mode:

```bash
git pull
python -m pip install -e ".[dev,web]"
```

If `pip` says everything is already installed but you still want to force a refresh:

```bash
python -m pip install --upgrade --force-reinstall "ontoviewer[web] @ git+https://github.com/ylgrst/ontoviewer.git"
```

OntoViewer also performs a lightweight GitHub release check on `ontoviewer serve` and `ontoviewer render`.
- It checks at most once per day thanks to a local cache.
- It prints a manual upgrade command when a newer tagged release is available.
- It does not update your environment automatically.
- Disable it per command with `--no-check-updates`.
- Disable it globally for a session with `ONTOVIEWER_DISABLE_UPDATE_CHECK=1`.

## Usage

### Local Web UI

Start the web UI:

```bash
ontoviewer serve --host 127.0.0.1 --port 8000
```

By default, `serve` also checks GitHub releases once per day and prints an upgrade notice if a newer tagged version is available.

OntoViewer now tries the requested port first and, if needed, automatically falls back to other common local ports such as `8080`, `18000`, `3000`, `5000`, and `8765`.

This automatic fallback is enabled by default through `--auto-port`.

If a fallback port is used:
- OntoViewer prints the final URL clearly in the terminal
- OntoViewer opens that exact URL in your default browser by default

If you prefer choosing a port yourself, common alternatives are:

```bash
ontoviewer serve --host 127.0.0.1 --port 8080
ontoviewer serve --host 127.0.0.1 --port 18000
```

If you want OntoViewer to fail instead of choosing another port automatically:

```bash
ontoviewer serve --host 127.0.0.1 --port 8000 --strict-port
```

If you do not want the browser to open automatically:

```bash
ontoviewer serve --host 127.0.0.1 --port 8000 --no-open-browser
```

If you do not want the release check for this command:

```bash
ontoviewer serve --host 127.0.0.1 --port 8000 --no-check-updates
```

In the graph UI:
- Use mouse wheel / trackpad to zoom.
- Drag background to pan.
- Use **Graph view / Family tree view / Mandala view** to switch layouts in the same rendered page.
- In Graph or Family tree view, Ctrl/⌘-click a meta-ontology class to add or drop it as a mandala sector.
- Use **Show relation edges / Hide relation edges** in either view. Graph view shows them by default; family-tree view starts with them hidden for readability.
- Use **Dark mode / Light mode** to switch the full rendered page theme, including the sidebar and background.
- Use the search bar to find node labels, then jump between matches with the left/right arrows.
- Use **Attach ontology nodes / Detach ontology nodes** to switch between ontology-anchored and free class layouts.
- Use **Collapse by ontology / Expand all** as a single toggle for switching between ontology-level overview and fully expanded view.
- Use **Show raw labels / Show human labels** to switch between ontology codes and human-readable labels.
- Click a class node to fold/unfold its whole descendant subclass tree into that class.
- Click an ontology entry in the legend to collapse or expand just that ontology in both graph view and family-tree view.
- Use the built-in legend to understand node and edge types.
- Shift-click a node to highlight it with its neighbourhood (0, 1 or 2 hops); everything else is dimmed, not hidden.
- Use **Relation edges** in the side panel to filter relations by property, or to keep **bridges only** (relations whose two ends belong to different ontologies).
- Use **Instances** to show or hide the individuals of each loaded instance file.
- Right-click a node or an edge to annotate it, and use **Export this view** to save a PNG or SVG.
- Use the handle on the edge of the side panel (or `H`) to fold the panel away.
- Click the graph once before using the arrow and zoom keys: keyboard navigation is bound to the graph, so that those keys can be typed in the search box.

Individuals are drawn as diamonds in graph view and as rounded boxes in family-tree view, linked to their classes by dotted `rdf:type` edges and to each other by their object properties.

In the Mandala view:
- Height encodes the layer: imported meta-ontology classes on top, the ontology's own classes in the middle, instantiated individuals at the bottom.
- Each pizza slice is a meta class you selected as a sector; a class sits in the slice of the nearest sector it descends from.
- Distance from the central axis is taxonomic depth below the sector's meta class, normalized per slice so the most specialised classes reach the rim.
- The central axis holds what every slice shares: the most general classes and anything not under a selected sector.
- An individual inherits the angle and radius of its type, so `rdf:type` reads as a near-vertical drop to the bottom disc.
- Drag to orbit, scroll to zoom, and click a node for its details. Move an ontology between the meta and ontology discs (or hide it) from the Layers panel.

Web UI features:
- Upload a local ontology file.
- Configure import recursion depth.
- Set optional RDF format.
- Choose default label mode (`human` or `raw`).
- Toggle the 3D mandala view on or off (leave it off for a smaller HTML file).
- Optionally upload instance files, a saved-views JSON file and a CSV of proposed missing classes, and open the result in meeting mode.
- Optionally enable an insecure SSL fallback for trusted remote import hosts with expired or broken certificates.
- Share the same dark/light theme between the web UI page and the embedded graph preview.
- Reload-safe result pages with a visible current-render status.
- Preview the generated graph inline.
- Download the generated HTML graph.

### CLI

Render a graph:

```bash
ontoviewer render /path/to/ontology.owl --output ontology_graph.html --max-depth 2
```

Options:
- `--max-depth`, `-d`: recursive import depth (`0` loads only the root ontology).
- `--output`, `-o`: output HTML file path.
- `--format`: force parser format (example: `xml`, `turtle`, `n3`, `nt`).
- `--label-mode`: initial display mode for class/property labels (`human` or `raw`).
- `--mandala/--no-mandala`: include the 3D mandala view (on by default). It inlines the vendored three.js runtime (~640 KB); use `--no-mandala` for a smaller file.
- `--allow-insecure-ssl`: retry remote imports without certificate verification when a remote host presents a broken or expired certificate.
- `--instances`: one or more instance files to load on top of the ontology, for example one file per part: `--instances valve.ttl rod.ttl`. Put the ontology file before this option.
- `--views`: JSON file of saved views to step through in the page (see [Mode comité](#mode-comité-meeting-mode)).
- `--missing`: CSV of classes proposed as missing, drawn as dashed "ghost" nodes.
- `--meeting/--no-meeting`: open the page in meeting mode.
- `--check-updates/--no-check-updates`: enable or disable the lightweight GitHub release check for that command.

After the command runs, open the generated HTML file in a browser.
The CLI summary includes loaded ontologies, total ontology references, and unresolved imports.

Edge conventions:
- `subClassOf`: solid blue arrow, no text label (reduced clutter).
- `property relation`: solid dark arrow, labeled with property name.
- `imports`: dashed orange arrow between ontology nodes.
- `ontology membership`: dashed gray arrow from ontology node to class node (visible when ontology nodes are attached).
- `rdf:type`: dotted violet arrow from an individual to its class.
- `relation between individuals`: curved teal arrow, labeled with property name.

Layout behavior:
- Root classes are attracted toward their ontology anchor.
- Subclasses are arranged around their direct parent class rather than the ontology center.
- In family-tree view, classes are arranged by hierarchy level so daughter classes descend from their mother class.
- In family-tree view, imported ontologies sit above the ontologies that import them, so dependency chains flow downward.
- In family-tree view, nodes are rendered as labeled boxes and edges use orthogonal routing for a more tree-like structure.
- Property relation edge visibility can be toggled independently in graph view and family-tree view.

## Mode comité (meeting mode)

OntoViewer can drive a review meeting where domain experts, who do not know ontologies, judge an ontology on concrete parts. One person projects and steers the page while another runs the discussion. Everything below is embedded in the generated HTML file: once rendered, the page needs neither Python nor a network connection.

Render the file **before** the meeting, on a machine with network access if the ontology imports remote ontologies:

```bash
ontoviewer render onto_gdt.ttl --max-depth 4 \
  --instances bielle.ttl vanne.ttl potence.ttl \
  --views views.json \
  --missing manques.csv \
  --meeting \
  --output comite.html
```

The render prints a warning for every name in `views.json` or `manques.csv` that matches nothing in the ontology (a module, class, individual, relation or file), so typos are caught at this point rather than in the room.

### What meeting mode changes

`--meeting`, the **Meeting mode** button, or the `M` key:
- larger nodes and text, for a projected screen;
- dark theme and human-readable labels;
- interface in French;
- side panel folded away (bring it back with the handle on the right edge, or `H`).

### Keyboard shortcuts

They work in every mode, whenever the cursor is not in a text field.

| Key | Action |
| --- | --- |
| `1` to `9` | Open the saved view with that number (the digit row also works unshifted on AZERTY keyboards) |
| `PageDown` or `N` | Next saved view |
| `PageUp` or `P` | Previous saved view |
| `R` | Recentre (on the highlighted nodes if there are any) |
| `E` | Show or hide relation edges |
| `F` | Full screen |
| `S` | Save the current view as a PNG image |
| `H` | Show or hide the side panel |
| `M` | Meeting mode on or off |

`PageDown` and `PageUp` are what presentation remotes send.

### Saved views (`views.json`)

A view is a named state of the page. The file holds a list of them; the first one opens when the page loads, and the first nine are bound to the digit keys.

| Key | Values | Default |
| --- | --- | --- |
| `name` | Text shown on the view's button. Required, unique. | |
| `type` | `"graph"`, `"tree"` or `"mandala"` | `"graph"` |
| `modules` | `{"collapsed": [...]}` folds those ontologies and expands the rest; `{"expanded": [...]}` alone expands those and folds the rest. In the mandala view a collapsed ontology is hidden. | all expanded |
| `instances` | Instance file(s) whose individuals are shown: a name, a list of names, or `"*"` for all. The extension is optional. | none |
| `highlight` | Classes or individuals to highlight, by label, local name or IRI. | none |
| `depth` | Neighbourhood kept lit around the highlighted nodes: `0`, `1` or `2` hops. | `1` |
| `edges` | `"all"`, `"none"`, `"bridges"`, or a list of properties to keep, by label or local name. | `"all"` |
| `sectors` | Mandala view only: meta classes to use as slices. | unchanged |
| `committee`, `piece` | Recorded with each annotation made in this view. | taken from a name such as `"Vanne · Conception"` |

Names are matched without regard to case. A complete example, with one view per part and committee:

```json
{
  "views": [
    {
      "name": "Bielle · Conception",
      "type": "graph",
      "modules": {"collapsed": ["manufacturing", "bfo.owl"]},
      "instances": "bielle.ttl",
      "highlight": ["Part", "FunctionalSurface", "GeometricalSpecification"],
      "depth": 1,
      "edges": ["has part", "specified by", "applies to", "references"]
    },
    {
      "name": "Vanne · Conception",
      "type": "graph",
      "modules": {"collapsed": ["manufacturing", "bfo.owl"]},
      "instances": "vanne.ttl",
      "highlight": ["Part", "FunctionalSurface", "GeometricalSpecification"],
      "depth": 1,
      "edges": ["has part", "specified by", "applies to", "references"]
    },
    {
      "name": "Potence · Conception",
      "type": "tree",
      "modules": {"expanded": ["design"]},
      "instances": "potence.ttl",
      "highlight": ["ToleranceSpecification"],
      "depth": 2,
      "edges": "none"
    },
    {
      "name": "Bielle · Fabrication",
      "type": "graph",
      "modules": {"expanded": ["manufacturing", "design"]},
      "instances": "bielle.ttl",
      "highlight": ["ManufacturingProcess", "Material"],
      "depth": 1,
      "edges": "bridges"
    },
    {
      "name": "Vanne · Fabrication",
      "type": "tree",
      "modules": {"expanded": ["manufacturing"]},
      "instances": "vanne.ttl",
      "highlight": ["AssemblyOperation"],
      "depth": 1,
      "edges": "none"
    },
    {
      "name": "Potence · Fabrication",
      "type": "mandala",
      "modules": {"collapsed": ["characteristics", "methods"]},
      "instances": "potence.ttl",
      "sectors": ["continuant", "occurrent"],
      "highlight": ["ManufacturingProcess"],
      "depth": 2
    },
    {
      "name": "Bielle · Métrologie",
      "type": "graph",
      "modules": {"expanded": ["methods", "characteristics"]},
      "instances": "bielle.ttl",
      "highlight": ["DatumFeature", "MeasurementProcess"],
      "depth": 1,
      "edges": "all"
    },
    {
      "name": "Vanne · Métrologie",
      "type": "graph",
      "modules": {"collapsed": ["manufacturing", "bfo.owl"]},
      "instances": "vanne.ttl",
      "highlight": ["TolerancedFeature", "GeometricalCharacteristic"],
      "depth": 1,
      "edges": "bridges"
    },
    {
      "name": "Ponts entre modules",
      "committee": "Métrologie",
      "piece": "Potence",
      "type": "graph",
      "modules": {"collapsed": ["bfo.owl", "rules"]},
      "instances": "*",
      "edges": "bridges"
    }
  ]
}
```

### Annotating during the session

Right-click a node or an edge (nodes only in the mandala view) to record the committee's verdict:

| Field | Values | Notes |
| --- | --- | --- |
| Jugement | `juste`, `ambigu`, `faux` | Required. Is what is shown correct? |
| Type | `élément`, `vocabulaire`, `pont`, `règle` | Required, `élément` by default. |
| Statut | `exprimable`, `en partie`, `non` | Optional. Can the ontology express this element? `exprimable` by default, `non` for a proposed class. |
| Gravité | `bloquant`, `important`, `confort` | Optional. Only ranks the fixes afterwards. |
| Commentaire | free text | Optional, in the expert's words. |

Comité and Pièce are filled in from the current view and can be corrected in the dialog. Statut and Jugement are independent: an element can be expressible and still wrongly modelled.

- A green, orange or red dot marks each annotated element, for the committee and piece of the current view.
- A counter shows the number of `juste` / `ambigu` / `faux` for the current committee and the provisional D2 score, `5 × (J + 0,5 A) / (J + A + F)`.
- Annotations are saved in the browser (`localStorage`) as they are made and are found again when the same file is reopened in the same browser. If the browser refuses to store them, the counter says so: export before closing the page.
- **Export capture grid (CSV)** writes one row per annotation with exactly these columns: `ID ; Comité ; Pièce ; Élément ; Classe(s) OntoGDT ; Statut ; Jugement ; Type ; Description ; Gravité ; Priorité`. The separator is `;` and the file is UTF-8 with a byte-order mark, so Excel in French opens it directly. `ID` is the committee's initial and a sequence number (`C-01`, `F-01`, `M-01`); `Priorité` is left empty at export: after the session, write in it the number of experts who listed the element among the three priorities of their scoring sheet.

### Proposed missing classes (`manques.csv`)

`--missing` takes a CSV whose first line names the columns. Only the name is required; a proposal without a module takes its parent's.

```csv
nom;module;parent supposé
ThreadedFeature;design;FunctionalSurface
ThreadPitchSpecification;;DimensionSpecification
GaugeBlock;methods;
```

Each proposal is drawn with a dashed outline in the graph and family-tree views, in its module and under its supposed parent (an existing class or another proposal), so the experts react to something concrete. Proposals can be annotated like any node and hidden from the side panel.

### Exporting a view

**Export this view** in the side panel saves what is on screen, with the saved view's name in the file name, for example `ontoviewer_vanne-conception_graphe.png`.
- **PNG** works in the three views and is an exact copy of the screen.
- **SVG** works in the graph and family-tree views. It is rebuilt from the positions and styles being drawn, so it is close to the screen without being a pixel copy.

## Project layout

```text
ontoviewer/
  cli.py         # command-line entrypoint
  loader.py      # ontology loading + recursive import resolution
  labels.py      # human-readable annotation label resolution
  visualize.py   # class/relation extraction + interactive graph rendering
  mandala.py     # individual extraction + mandala payload/geometry reference
  meeting.py     # instance files, saved views, bridges, missing classes, capture-grid CSV
  meeting_script.py  # browser-side meeting layer (highlight, views, annotation, export)
  webapp.py      # Flask local web UI
  model.py       # shared dataclasses
  vendor/three/  # vendored three.js r134 runtime, inlined for the mandala view
tests/
  test_loader.py # recursive import traversal tests
```

## Tests

```bash
pytest
```

## Notes and current limits

- Import loading relies on import IRIs being resolvable from your environment.
- Remote import retrieval failures are reported as warnings; graph generation still completes with available ontologies.
- Some ontology hosts publish expired TLS certificates. OntoViewer keeps strict verification by default, but the CLI flag `--allow-insecure-ssl` and the matching Web UI checkbox let you opt into a fallback retry for trusted hosts only.
- Class/property node labels use annotation metadata (`rdfs:label`, `skos:prefLabel`, `IAO_0000111`, etc.) when present, then fall back to IRI-derived codes.
- The mandala view inlines the vendored three.js runtime, adding ~640 KB to each generated HTML file; disable it with `--no-mandala` (CLI) or the Web UI checkbox when size matters.
- The mandala's sector and radius geometry runs in the browser; `ontoviewer/mandala.py` holds a unit-tested Python reference of the same algorithm, and the two are kept in step.
- Mandala search covers classes only, not individuals. A class descending from two unrelated sectors is placed in its nearest slice, with the others listed in its info panel.
- The mandala view does not draw proposed missing classes, and only its nodes (not its edges) can be annotated.
- In the family-tree view an individual is placed once, under its most specific type; its other types are drawn as dotted edges.
- A "bridge" is a relation whose two ends belong to different ontologies. Subclass links that cross ontologies are not counted as bridges.
- An ontology with a very large number of individuals now shows them in the graph and family-tree views too; hide them from the **Instances** section of the side panel if they swamp the classes.

## License

MIT (see `LICENSE`).
