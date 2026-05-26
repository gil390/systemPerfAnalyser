from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DrawioGeometry:
    x: float | None = None
    y: float | None = None
    width: float | None = None
    height: float | None = None


@dataclass
class DrawioComponent:
    id: str
    name: str
    style: str
    geometry: DrawioGeometry
    properties: dict[str, Any] = field(default_factory=dict)
    note_id: str | None = None


@dataclass
class DrawioLink:
    id: str
    name: str
    source_id: str | None
    target_id: str | None
    source_name: str | None
    target_name: str | None
    style: str
    properties: dict[str, Any] = field(default_factory=dict)
    note_id: str | None = None


@dataclass
class DrawioNote:
    id: str
    name: str
    text: str
    style: str
    geometry: DrawioGeometry
    attached_to_id: str | None = None
    attached_to_name: str | None = None
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass
class DrawioArchitecture:
    page_name: str
    components: list[DrawioComponent]
    links: list[DrawioLink]
    notes: list[DrawioNote]
