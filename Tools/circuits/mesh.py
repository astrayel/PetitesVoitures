"""Surfaces courbes des circuits : grille de points -> maillage GLB importé par Unreal (Saved/Assets/surfaces)."""
import json
import math
import struct
from pathlib import Path

import numpy as np

OUTPUT = Path(__file__).resolve().parents[2] / "Saved" / "Assets" / "surfaces"
UP = np.array([0.0, 0.0, 1.0])
CREASE = math.cos(math.radians(40))


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-9)


def spline(control, step=20.0, closed=True):
    """Courbe du jeu (FPVRoute::Build) : passe par chaque point, pas régulier."""
    control = np.asarray(control, float)
    count = len(control)
    pick = (lambda i: control[i % count]) if closed else (lambda i: control[min(max(i, 0), count - 1)])
    dense = []
    for i in range(count if closed else count - 1):
        p0, p1, p2, p3 = pick(i - 1), pick(i), pick(i + 1), pick(i + 2)
        t = np.linspace(0, 1, 32, endpoint=False)[:, None]
        m1, m2 = (p2 - p0) / 2, (p3 - p1) / 2
        dense.append((2 * t**3 - 3 * t**2 + 1) * p1 + (t**3 - 2 * t**2 + t) * m1 + (3 * t**2 - 2 * t**3) * p2 + (t**3 - t**2) * m2)
    dense = np.concatenate(dense + [pick(0 if closed else count - 1)[None]])
    walked = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))])
    steps = max(2, round(walked[-1] / step))
    return np.stack([np.interp(np.linspace(0, walked[-1], steps + 1), walked, dense[:, k]) for k in range(dense.shape[1])], axis=1)


def sweep(path, profile, ups=None, bank=None):
    """Fait glisser un profil [(latéral, hauteur), ...] de gauche à droite le long d'un chemin ; bank : dévers en degrés, positif vers la droite."""
    path = np.asarray(path, float)
    closed = np.allclose(path[0], path[-1])
    ahead = np.gradient(path, axis=0)
    if closed:
        ahead[0] = ahead[-1] = path[1] - path[-2]
    ahead = unit(ahead)
    ups = np.broadcast_to(UP, path.shape) if ups is None else np.asarray(ups, float)
    side = unit(np.cross(ups, ahead))
    normal = np.cross(ahead, side)
    if bank is not None:
        angle = np.radians(np.asarray(bank, float))[:, None]
        side, normal = side * np.cos(angle) - normal * np.sin(angle), normal * np.cos(angle) + side * np.sin(angle)
    profile = np.asarray(profile, float)
    return path[:, None] + side[:, None] * profile[None, :, :1] + normal[:, None] * profile[None, :, 1:]


def write(name, grid):
    """grid[ligne][colonne] = point en cm ; visible du côté où, lignes vers l'avant, les colonnes vont à droite."""
    grid = np.asarray(grid, float)
    rows, columns = grid.shape[:2]
    a, b, c, d = grid[:-1, :-1], grid[:-1, 1:], grid[1:, :-1], grid[1:, 1:]
    corners = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([b, d, c], 2).reshape(-1, 3, 3)])
    index = np.arange(rows * columns).reshape(rows, columns)
    ids = np.concatenate([np.stack([index[:-1, :-1], index[:-1, 1:], index[1:, :-1]], 2).reshape(-1, 3),
                          np.stack([index[:-1, 1:], index[1:, 1:], index[1:, :-1]], 2).reshape(-1, 3)])
    # Repère main gauche d'Unreal, d'où le signe.
    normals = unit(-np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]))
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) > 1e-3
    ids, normals, corners = ids[area], normals[area], corners[area]
    # Lissage : moyenne des faces du sommet, sauf celles au-delà d'une arête vive.
    shared = [[] for _ in range(rows * columns)]
    _, same = np.unique(np.round(grid.reshape(-1, 3), 2), axis=0, return_inverse=True)
    same = same.reshape(-1)
    for face, trio in enumerate(ids):
        for vertex in trio:
            shared[same[vertex]].append(face)
    smooth = np.empty((len(ids), 3, 3))
    for face, trio in enumerate(ids):
        for k, vertex in enumerate(trio):
            near = normals[shared[same[vertex]]]
            smooth[face, k] = near[near @ normals[face] > CREASE].sum(axis=0)
    smooth = unit(smooth)

    def gltf(vectors, scale=1.0):
        return (vectors.reshape(-1, 3)[:, [0, 2, 1]] * scale).astype("<f4")

    positions, directions = gltf(corners, 0.01), gltf(smooth)
    texture = np.stack([corners.reshape(-1, 3)[:, 0], corners.reshape(-1, 3)[:, 1]], 1).astype("<f4") / 100
    data = positions.tobytes() + directions.tobytes() + texture.tobytes()
    count = len(positions)
    views, offset = [], 0
    for size in (12, 12, 8):
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": size * count})
        offset += size * count
    scene = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": name}],
             "meshes": [{"name": name, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}}]}],
             "accessors": [{"bufferView": 0, "componentType": 5126, "count": count, "type": "VEC3",
                            "min": positions.min(0).tolist(), "max": positions.max(0).tolist()},
                           {"bufferView": 1, "componentType": 5126, "count": count, "type": "VEC3"},
                           {"bufferView": 2, "componentType": 5126, "count": count, "type": "VEC2"}],
             "bufferViews": views, "buffers": [{"byteLength": len(data)}]}
    text = json.dumps(scene).encode()
    text += b" " * (-len(text) % 4)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    content = struct.pack("<4sIIII", b"glTF", 2, 12 + 8 + len(text) + 8 + len(data), len(text), 0x4E4F534A) + text + struct.pack("<II", len(data), 0x004E4942) + data
    target = OUTPUT / f"{name}.glb"
    if not target.exists() or target.read_bytes() != content:
        target.write_bytes(content)
