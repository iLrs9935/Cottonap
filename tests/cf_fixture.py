"""Synthetic v1 responses and local files for deterministic API tests. No real keys or downloads."""

import hashlib
import io
import json
from urllib.parse import urlparse
from zipfile import ZipFile

from murmurhash2 import murmurhash2

from cottonap.curseforge import BASE, MIRROR


def archive(files):
    buf = io.BytesIO()
    with ZipFile(buf, "w") as z:
        for name, text in files.items():
            z.writestr(name, text)
    return buf.getvalue()


def manifest():
    return {
        "manifestType": "minecraftModpack",
        "manifestVersion": 1,
        "name": "Island Camp",
        "version": "1.0",
        "minecraft": {"version": "1.21.1", "modLoaders": [{"id": "neoforge-21.1.269", "primary": True}]},
        "files": [{"projectID": n, "fileID": n * 100, "required": True} for n in (1, 2, 3, 5, 6)]
        + [{"projectID": 555, "fileID": 999, "required": False}],
        "overrides": "settings",
    }


class Response:
    def __init__(self, payload, status=200, location=None):
        self.payload = payload
        self.status_code = status
        self.is_redirect = location is not None
        self.headers = {"Location": location} if location else {}

    def json(self):
        return self.payload

    def iter_content(self, n):
        yield self.payload

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def raise_for_status(self):
        assert self.status_code == 200


class FakeAPI:
    def __init__(self):
        self.mirror = False
        self.calls = []
        self.downloads = []
        self.projects = {}
        self.files = {}
        self.blobs = {}
        self.status = 200
        self.redirect = False
        self.add(1, "Lighthouse", deps=[(2, 3), (99, 2), (90, 1), (91, 6)])
        self.add(2, "Sea Library", deps=[(3, 3)])
        self.add(3, "Kernel Base", deps=[(1, 3)])
        self.add(
            4,
            "Island Camp",
            4471,
            payload=archive({"manifest.json": json.dumps(manifest()), "settings/config/my-file.json": "{}"}),
        )
        self.add(5, "Grass Details", 12, payload=archive({"pack.mcmeta": "{}"}))
        self.add(6, "Lit Sky", 6552, payload=archive({"shaders/README": "ok"}))

    def add(self, pid, name, classid=6, deps=(), payload=None):
        slug = name.lower().replace(" ", "-")
        fid = pid * 100
        filename = slug + "-1.0" + (".jar" if classid == 6 else ".zip")
        data = payload or archive(
            {
                "META-INF/neoforge.mods.toml": f'[[mods]]\nmodId="{slug.replace("-", "_")}"\ndisplayName="{name}"\nversion="1.0"'
            }
        )
        self.blobs[fid] = data
        self.projects[pid] = {
            "id": pid,
            "gameId": 432,
            "classId": classid,
            "name": name,
            "slug": slug,
            "summary": "Local fixture",
            "authors": [{"name": "Test Author"}],
            "downloadCount": 100,
            "logo": None,
            "categories": [{"name": "Technology"}],
            "allowModDistribution": True,
        }
        self.files[fid] = {
            "id": fid,
            "modId": pid,
            "fileName": filename,
            "fileLength": len(data),
            "gameId": 432,
            "isAvailable": True,
            "displayName": name + " 1.0",
            "gameVersions": ["NeoForge", "1.21.1"],
            "releaseType": 1,
            "hashes": [{"algo": 1, "value": hashlib.sha1(data).hexdigest()}],
            "fileFingerprint": murmurhash2(data.translate(None, b"\x20\x0a\x09\x0d"), 1),
            "downloadUrl": f"https://edge.forgecdn.net/files/{fid}/1/{filename}",
            "fileDate": "2026-06-21T00:00:00Z",
            "dependencies": [{"modId": n, "relationType": r} for n, r in deps],
        }

    def request(self, method, url, **kwargs):
        origin = MIRROR if self.mirror else BASE
        assert url.startswith(origin)
        assert kwargs["allow_redirects"] is False
        if self.mirror:
            assert "x-api-key" not in kwargs["headers"]
        else:
            assert kwargs["headers"]["x-api-key"] == "fake-integration-key"
        path = url[len(origin) :]
        body = kwargs["json"]
        params = kwargs["params"]
        self.calls.append((method, path, params))
        if self.status != 200:
            return Response({}, self.status)
        if path == "games/432":
            data = {"id": 432}
        elif path == "categories":
            data = [{"name": "Technology", "id": 412, "classId": params["classId"]}]
        elif path == "mods/search":
            data = [
                p
                for p in self.projects.values()
                if p["classId"] == params["classId"]
                and params.get("searchFilter", "").lower() in p["name"].lower()
                and params.get("slug", p["slug"]) == p["slug"]
            ]
            return Response({"data": data, "pagination": {"totalCount": len(data)}})
        elif path == "mods":
            data = [self.projects[i] for i in body["modIds"]]
        elif path == "mods/files":
            data = [self.files[i] for i in body["fileIds"]]
        elif path == "fingerprints/432":
            data = {
                "exactMatches": [
                    {"file": f} for f in self.files.values() if f["fileFingerprint"] in body["fingerprints"]
                ]
            }
        else:
            parts = path.split("/")
            pid = int(parts[1])
            if len(parts) == 2:
                data = self.projects[pid]
            elif len(parts) == 3:
                data = [row for row in self.files.values() if row["modId"] == pid]
            else:
                data = self.files[int(parts[3])]
        return Response({"data": data})

    def get(self, url, **kwargs):
        host = urlparse(url).hostname
        self.downloads.append((host, "x-api-key" in kwargs["headers"]))
        if host == "edge.forgecdn.net" and not self.mirror:
            assert kwargs["headers"]["x-api-key"] == "fake-integration-key"
            if self.redirect:
                return Response(None, 302, url.replace("edge.forgecdn.net", "mediafilez.forgecdn.net"))
        else:
            assert not kwargs["headers"]
        return Response(self.blobs[int(urlparse(url).path.split("/")[2])])
