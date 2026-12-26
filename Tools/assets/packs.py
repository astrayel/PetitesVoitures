"""Objets des packs Fab : packs.json nomme chaque maillage, seul ("Nom": "chemin") ou par dossier.

"dossier/": {"prefix", "take", "turn"} reprend SM_<nom> pour chaque nom de "take" sous <prefix><nom> ; "*" vaut le nom lui-même, ou « sous-dossier/nom ».
"turn" amène la façade du modèle vers +X, comme nos propres objets.
"""
import json
from pathlib import Path


def packs():
    """Nom -> (chemin dans /Game, rotation)."""
    found = {}
    for key, value in json.loads(Path(__file__).with_name("packs.json").read_text(encoding="utf-8")).items():
        if isinstance(value, str):
            found[key] = value, 0
            continue
        for item in value["take"].split():
            name = item.rsplit("/", 1)[-1]
            found[value["prefix"] + name] = f"{key.replace('*', item.split('/')[0])}SM_{name}", value.get("turn", 0)
    return found
