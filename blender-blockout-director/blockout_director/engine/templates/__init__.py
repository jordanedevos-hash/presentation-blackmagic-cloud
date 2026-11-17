"""Template library: ready-made shots, each one named move with what it says and its numbers.

Ported from Sirio Berati's camera-control engine (MIT): engine/cinematic/src/templates/.
Coordinates are the engine's (Y up, ground X/Z, yaw 0 faces +Z), in metres and seconds.
"""

from __future__ import annotations

FAMILIES = {
    "CAM": "Mouvements caméra",
    "ANG": "Angles & valeurs de plan",
    "ACT": "Action",
    "OBJ": "Objets & véhicules",
    "ONE": "Plans-séquences",
}


class Template:
    def __init__(self, id, name_fr, name_en, says_fr, says_en, numbers, actors, shots, set="lab", tags=(),
                 clock=None, objects=None):
        self.clock, self.objects = clock, objects or []
        self.id, self.name_fr, self.name_en = id, name_fr, name_en
        self.says_fr, self.says_en, self.numbers = says_fr, says_en, numbers
        self.actors, self.shots, self.set, self.tags = actors, shots, set, tuple(tags)
        self.family = id[:3]

    @property
    def duration(self):
        from ..film import Film
        return Film.from_template(self.id).duration


REGISTRY: dict[str, Template] = {}


def T(id, name_fr, name_en, says_fr, says_en, numbers, actors, shots, set="lab", tags=(), clock=None, objects=None):
    t = Template(id, name_fr, name_en, says_fr, says_en, numbers, actors, shots, set, tags, clock, objects)
    REGISTRY[id] = t
    return t


def get(template_id: str) -> Template:
    _load()
    if template_id in REGISTRY:
        return REGISTRY[template_id]
    # accept a prefix like "CAM06"
    for k, v in REGISTRY.items():
        if k.split("-")[0] == template_id or k.lower() == template_id.lower():
            return v
    raise KeyError(f"unknown template '{template_id}'")


def all_templates():
    _load()
    return list(REGISTRY.values())


_loaded = False


def _load():
    global _loaded
    if _loaded:
        return
    _loaded = True
    from . import action, angles, cameras, objects, oners  # noqa: F401
