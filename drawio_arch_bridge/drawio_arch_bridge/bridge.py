from __future__ import annotations

import base64
import html
import re
import uuid
import zlib
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

from .models import DrawioArchitecture, DrawioComponent, DrawioGeometry, DrawioLink, DrawioNote

def drawio_value_to_text(value: str) -> str:
    if not value:
        return ""

    value = value.replace("<br>", "\n")
    value = value.replace("<br/>", "\n")
    value = value.replace("<br />", "\n")

    value = re.sub(r"<[^>]+>", "", value)

    return html.unescape(value).strip()

class DrawioArchitectureBridge:
    """
    Brique indépendante pour lire, modifier et réécrire un fichier draw.io.

    Convention V1 :
    - un vertex normal = composant système
    - un vertex dont le style contient "shape=note" = note
    - un edge entre composants = lien système
    - une note reliée graphiquement à un composant décrit ce composant
    - une note nommée "Note <nom_du_lien>" décrit le lien nommé <nom_du_lien>
    - le contenu des notes peut être du YAML simple
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.tree: ET.ElementTree | None = None
        self.root: ET.Element | None = None
        self.diagram: ET.Element | None = None
        self.graph_model: ET.Element | None = None
        self.graph_root: ET.Element | None = None
        self.page_name: str = "Page-1"
        self._diagram_was_compressed = False

    def load(self) -> "DrawioArchitectureBridge":
        self.tree = ET.parse(self.path)
        self.root = self.tree.getroot()
        self.diagram = self.root.find("diagram")
        if self.diagram is None:
            raise ValueError("Aucun élément <diagram> trouvé dans le fichier draw.io")

        self.page_name = self.diagram.attrib.get("name", "Page-1")
        graph_model = self.diagram.find("mxGraphModel")

        if graph_model is None:
            encoded = (self.diagram.text or "").strip()
            if not encoded:
                raise ValueError("Diagramme vide ou format non reconnu")
            self._diagram_was_compressed = True
            xml_text = self._decode_compressed_diagram(encoded)
            graph_model = ET.fromstring(xml_text)
            self.diagram.clear()
            self.diagram.set("name", self.page_name)
            self.diagram.append(graph_model)
        else:
            self._diagram_was_compressed = False

        self.graph_model = graph_model
        self.graph_root = graph_model.find("root")
        if self.graph_root is None:
            raise ValueError("Aucun élément <root> trouvé dans <mxGraphModel>")
        return self

    def extract_architecture(self) -> DrawioArchitecture:
        self._ensure_loaded()
        cells = self._cells_by_id()

        note_ids = {cid for cid, cell in cells.items() if self._is_note(cell)}
        component_cells = [c for c in cells.values() if self._is_component(c, note_ids)]
        system_edge_cells = [c for c in cells.values() if self._is_system_link(c, cells, note_ids)]
        note_cells = [cells[cid] for cid in note_ids]

        notes = [self._make_note(cell, cells) for cell in note_cells]
        notes_by_id = {n.id: n for n in notes}
        notes_by_name = {n.name: n for n in notes if n.name}

        components: list[DrawioComponent] = []
        for cell in component_cells:
            note = self._find_note_attached_to(cell.attrib["id"], notes)
            components.append(
                DrawioComponent(
                    id=cell.attrib["id"],
                    name=self._cell_value(cell),
                    style=cell.attrib.get("style", ""),
                    geometry=self._geometry(cell),
                    properties=note.properties if note else {},
                    note_id=note.id if note else None,
                )
            )

        links: list[DrawioLink] = []
        for cell in system_edge_cells:
            name = self._edge_label(cell)
            note = notes_by_name.get(f"Note {name}") if name else None
            source_id = cell.attrib.get("source")
            target_id = cell.attrib.get("target")
            links.append(
                DrawioLink(
                    id=cell.attrib["id"],
                    name=name,
                    source_id=source_id,
                    target_id=target_id,
                    source_name=self._cell_value(cells[source_id]) if source_id in cells else None,
                    target_name=self._cell_value(cells[target_id]) if target_id in cells else None,
                    style=cell.attrib.get("style", ""),
                    properties=note.properties if note else {},
                    note_id=note.id if note else None,
                )
            )

        return DrawioArchitecture(self.page_name, components, links, notes)

    def update_note_text(self, note_name: str, text: str) -> None:
        """Met à jour une note existante par son nom visible."""
        self._ensure_loaded()
        for cell in self._cells_by_id().values():
            if self._is_note(cell) and self._note_title(cell) == note_name:
                cell.set("value", self._escape_value(f"{note_name}\n{text}" if not text.startswith(note_name) else text))
                return
        raise KeyError(f"Note introuvable: {note_name}")

    def upsert_component_note(self, component_name: str, note_text: str, note_name: str | None = None) -> str:
        """Crée ou met à jour une note reliée graphiquement à un composant."""
        self._ensure_loaded()
        cells = self._cells_by_id()
        component = self._find_vertex_by_name(component_name, exclude_notes=True)
        if component is None:
            raise KeyError(f"Composant introuvable: {component_name}")

        existing_note = self._find_note_attached_to(component.attrib["id"], self.extract_architecture().notes)
        if existing_note:
            self.update_note_text(existing_note.name, note_text)
            return existing_note.id

        geom = self._geometry(component)
        note_id = self._new_id("note")
        edge_id = self._new_id("note_edge")
        label = note_name or f"Note {component_name}"
        note_cell = self._make_note_cell(note_id, label, note_text, (geom.x or 0) - 170, geom.y or 0, 140, 80)
        edge_cell = self._make_edge_cell(edge_id, "", note_id, component.attrib["id"], dashed=True)
        self.graph_root.append(note_cell)
        self.graph_root.append(edge_cell)
        return note_id

    def upsert_link_note(self, link_name: str, note_text: str) -> str:
        """Crée ou met à jour une note nommée 'Note <link_name>' pour documenter un lien."""
        self._ensure_loaded()
        note_name = f"Note {link_name}"
        for cell in self._cells_by_id().values():
            if self._is_note(cell) and self._note_title(cell) == note_name:
                cell.set("value", self._escape_value(f"{note_name}\n{note_text}"))
                return cell.attrib["id"]

        link = self._find_edge_by_name(link_name)
        if link is None:
            raise KeyError(f"Lien introuvable: {link_name}")

        # Position approximative : milieu des deux composants si possible.
        cells = self._cells_by_id()
        x, y = 300.0, 250.0
        source = cells.get(link.attrib.get("source", ""))
        target = cells.get(link.attrib.get("target", ""))
        if source is not None and target is not None:
            gs = self._geometry(source)
            gt = self._geometry(target)
            if gs.x is not None and gt.x is not None:
                x = (gs.x + gt.x) / 2
            if gs.y is not None and gt.y is not None:
                y = max(gs.y, gt.y) + 120

        note_id = self._new_id("note")
        note_cell = self._make_note_cell(note_id, note_name, note_text, x, y, 180, 100)
        self.graph_root.append(note_cell)
        return note_id

    def set_component_fill_color(self, component_name: str, color: str) -> None:
        """Exemple de modification graphique : change la couleur de fond d'un composant."""
        self._ensure_loaded()
        cell = self._find_vertex_by_name(component_name, exclude_notes=True)
        if cell is None:
            raise KeyError(f"Composant introuvable: {component_name}")
        cell.set("style", self._set_style_key(cell.attrib.get("style", ""), "fillColor", color))

    def set_link_stroke_color(self, link_name: str, color: str) -> None:
        """Exemple de modification graphique : change la couleur d'un lien."""
        self._ensure_loaded()
        cell = self._find_edge_by_name(link_name)
        if cell is None:
            raise KeyError(f"Lien introuvable: {link_name}")
        cell.set("style", self._set_style_key(cell.attrib.get("style", ""), "strokeColor", color))

    def save(self, path: str | Path | None = None, compress_diagram: bool = False) -> Path:
        """Sauvegarde le .drawio. Par défaut, sauvegarde en XML non compressé, plus simple à versionner."""
        self._ensure_loaded()
        output = Path(path) if path else self.path
        if compress_diagram:
            xml_text = ET.tostring(self.graph_model, encoding="unicode")
            encoded = self._encode_compressed_diagram(xml_text)
            self.diagram.clear()
            self.diagram.set("name", self.page_name)
            self.diagram.text = encoded

        ET.indent(self.tree, space="  ")
        self.tree.write(output, encoding="utf-8", xml_declaration=False)
        return output

    # ---------- internals ----------

    def _ensure_loaded(self) -> None:
        if self.tree is None or self.graph_root is None:
            raise RuntimeError("Appeler load() avant d'utiliser cette brique")

    def _cells_by_id(self) -> dict[str, ET.Element]:
        return {cell.attrib["id"]: cell for cell in self.graph_root.findall("mxCell") if "id" in cell.attrib}

    @staticmethod
    def _decode_compressed_diagram(data: str) -> str:
        raw = base64.b64decode(data)
        inflated = zlib.decompress(raw, -15)
        return unquote(inflated.decode("utf-8"))

    @staticmethod
    def _encode_compressed_diagram(xml_text: str) -> str:
        quoted = quote(xml_text, safe="~()*!.")
        compressor = zlib.compressobj(level=9, wbits=-15)
        compressed = compressor.compress(quoted.encode("utf-8")) + compressor.flush()
        return base64.b64encode(compressed).decode("ascii")

    @staticmethod
    def _cell_value(cell: ET.Element) -> str:
        value = html.unescape(cell.attrib.get("value", ""))

        # draw.io peut représenter les retours ligne avec des <br>,
        # mais aussi avec des blocs <div>...</div><div>...</div>
        value = re.sub(r"</div>\s*<div[^>]*>", "\n", value)
        value = re.sub(r"</p>\s*<p[^>]*>", "\n", value)

        value = re.sub(r"<br\s*/?>", "\n", value)

        # Nettoyage des balises restantes
        value = re.sub(r"<[^>]+>", "", value)

        return value.strip()
    def _edge_label(self, edge_cell: ET.Element) -> str:
        value = self._cell_value(edge_cell)
        if value:
            return value
        edge_id = edge_cell.attrib.get("id")
        if not edge_id:
            return ""
        for cell in self._cells_by_id().values():
            if cell.attrib.get("parent") == edge_id and "edgeLabel" in cell.attrib.get("style", ""):
                label = self._cell_value(cell)
                if label:
                    return label
        return ""

    def _note_title(self, cell: ET.Element) -> str:
        text = self._cell_value(cell)
        return text.splitlines()[0].strip() if text else ""

    @staticmethod
    def _escape_value(text: str) -> str:
        return html.escape(text).replace("\n", "<br>")

    @staticmethod
    def _is_note(cell: ET.Element) -> bool:
        return cell.attrib.get("vertex") == "1" and "shape=note" in cell.attrib.get("style", "")

    def _is_component(self, cell: ET.Element, note_ids: set[str]) -> bool:
        value = self._cell_value(cell)
        return (
            cell.attrib.get("vertex") == "1"
            and cell.attrib.get("parent") == "1"
            and cell.attrib.get("id") not in {"0", "1"}
            and cell.attrib.get("id") not in note_ids
            and value != ""
            and "\n" not in value
        )

    @staticmethod
    def _is_edge(cell: ET.Element) -> bool:
        return cell.attrib.get("edge") == "1"

    def _is_system_link(self, cell: ET.Element, cells: dict[str, ET.Element], note_ids: set[str]) -> bool:
        if not self._is_edge(cell):
            return False
        source_id = cell.attrib.get("source")
        target_id = cell.attrib.get("target")
        if not source_id or not target_id:
            return False
        return source_id not in note_ids and target_id not in note_ids

    @staticmethod
    def _geometry(cell: ET.Element) -> DrawioGeometry:
        geom = cell.find("mxGeometry")
        if geom is None:
            return DrawioGeometry()

        def f(name: str) -> float | None:
            value = geom.attrib.get(name)
            return float(value) if value is not None else None

        return DrawioGeometry(x=f("x"), y=f("y"), width=f("width"), height=f("height"))

    def _make_note(self, cell: ET.Element, cells: dict[str, ET.Element]) -> DrawioNote:
        attached_to_id = None
        attached_to_name = None
        note_id = cell.attrib["id"]
        for edge in cells.values():
            if edge.attrib.get("edge") != "1":
                continue
            src = edge.attrib.get("source")
            tgt = edge.attrib.get("target")
            other = None
            if src == note_id and tgt in cells:
                other = tgt
            elif tgt == note_id and src in cells:
                other = src
            if other:
                attached_to_id = other
                attached_to_name = self._cell_value(cells[other])
                break

        text = self._cell_value(cell)
        return DrawioNote(
            id=note_id,
            name=text.splitlines()[0].strip() if text else "",
            text=text,
            style=cell.attrib.get("style", ""),
            geometry=self._geometry(cell),
            attached_to_id=attached_to_id,
            attached_to_name=attached_to_name,
            properties=self._parse_note_properties(text),
        )

    @staticmethod
    def _parse_note_properties(text: str) -> dict[str, Any]:
        if not text:
            return {}
        lines = text.splitlines()
        # Si la première ligne commence par "Note ...", on la retire pour garder le YAML.
        if lines and lines[0].strip().lower().startswith("note "):
            lines = lines[1:]
        payload = "\n".join(lines).strip()
        if not payload:
            return {}
        if yaml is not None:
            try:
                parsed = yaml.safe_load(payload)
                return parsed if isinstance(parsed, dict) else {}
            except Exception:
                return {}
        # fallback très simple key: value
        props: dict[str, Any] = {}
        for line in payload.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                props[k.strip()] = v.strip()
        return props

    @staticmethod
    def _find_note_attached_to(target_id: str, notes: list[DrawioNote]) -> DrawioNote | None:
        for note in notes:
            if note.attached_to_id == target_id:
                return note
        return None

    def _find_vertex_by_name(self, name: str, exclude_notes: bool) -> ET.Element | None:
        for cell in self._cells_by_id().values():
            if cell.attrib.get("vertex") == "1" and self._cell_value(cell) == name:
                if exclude_notes and self._is_note(cell):
                    continue
                return cell
        return None

    def _find_edge_by_name(self, name: str) -> ET.Element | None:
        for cell in self._cells_by_id().values():
            if cell.attrib.get("edge") == "1" and self._edge_label(cell) == name:
                return cell
        return None

    @staticmethod
    def _new_id(prefix: str) -> str:
        return f"{prefix}_{uuid.uuid4().hex[:12]}"

    def _make_note_cell(self, cell_id: str, label: str, text: str, x: float, y: float, w: float, h: float) -> ET.Element:
        cell = ET.Element(
            "mxCell",
            {
                "id": cell_id,
                "value": self._escape_value(f"{label}\n{text}" if not text.startswith(label) else text),
                "style": "shape=note;whiteSpace=wrap;html=1;backgroundOutline=1;darkOpacity=0.05;",
                "vertex": "1",
                "parent": "1",
            },
        )
        ET.SubElement(cell, "mxGeometry", {"x": str(x), "y": str(y), "width": str(w), "height": str(h), "as": "geometry"})
        return cell

    @staticmethod
    def _make_edge_cell(cell_id: str, label: str, source: str, target: str, dashed: bool = False) -> ET.Element:
        style = "endArrow=none;html=1;rounded=0;"
        if dashed:
            style += "dashed=1;"
        cell = ET.Element(
            "mxCell",
            {
                "id": cell_id,
                "value": html.escape(label),
                "style": style,
                "edge": "1",
                "parent": "1",
                "source": source,
                "target": target,
            },
        )
        ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
        return cell

    @staticmethod
    def _set_style_key(style: str, key: str, value: str) -> str:
        parts = [p for p in style.split(";") if p]
        replaced = False
        for i, part in enumerate(parts):
            if part.startswith(f"{key}="):
                parts[i] = f"{key}={value}"
                replaced = True
                break
        if not replaced:
            parts.append(f"{key}={value}")
        return ";".join(parts) + ";"
