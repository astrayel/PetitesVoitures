"""Client minimal de l'API ComfyUI, partagé par les générateurs. Bibliothèque standard seule."""
import json
import mimetypes
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

DEFAULT_SERVER = "http://127.0.0.1:8199"


class Graph(dict):
    """Graphe au format API ; node() rend une fonction donnant la référence de la n-ième sortie."""

    def node(self, kind, **inputs):
        key = str(len(self) + 1)
        self[key] = {"class_type": kind, "inputs": inputs}
        return lambda output=0: [key, output]


def call(server, route, data=None, headers=None):
    request = urllib.request.Request(f"{server}/api/{route}", data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(request) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        raise SystemExit(f"{route} : {error.code} {error.read().decode(errors='replace')}")


def upload(server, image):
    boundary = uuid.uuid4().hex
    mime = mimetypes.guess_type(image.name)[0] or "application/octet-stream"
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{uuid.uuid4().hex}{image.suffix}"\r\n'
            f"Content-Type: {mime}\r\n\r\n").encode()
    body = head + image.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    return json.loads(call(server, "upload/image", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"}))["name"]


def run(server, graph, output):
    """Exécute le graphe et écrit son dernier fichier sauvegardé de même extension que output."""
    started = time.time()
    job = json.loads(call(server, "prompt", json.dumps({"prompt": graph}).encode(), {"Content-Type": "application/json"}))["prompt_id"]
    while not (entry := json.loads(call(server, f"history/{job}")).get(job)):
        time.sleep(1)
    if entry["status"]["status_str"] != "success":
        raise SystemExit(json.dumps(entry["status"]["messages"][-1], ensure_ascii=False)[:4000])
    saved = [item for node in entry["outputs"].values() for items in node.values() if isinstance(items, list)
             for item in items if isinstance(item, dict) and item.get("filename", "").endswith(output.suffix)][-1]
    query = urllib.parse.urlencode({key: saved[key] for key in ("filename", "subfolder", "type")})
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(call(server, f"view?{query}"))
    print(f"{output} : {output.stat().st_size / 1e6:.1f} Mo en {time.time() - started:.0f} s", flush=True)
