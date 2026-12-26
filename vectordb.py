"""The vectors, in Qdrant: a server program of its own, started when it is needed and ended with this program. No torch here.
Run by itself, this downloads Qdrant."""
import base64, ctypes, hashlib, io, json, os, secrets, socket, subprocess, sys, time, urllib.request, warnings, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

VERSION, SHA = "1.21.0", "204f52da70a6dc6b2efb8e28566a622c5cc5dad8b869578543d6c03c3677446a"
URL = f"https://github.com/qdrant/qdrant/releases/download/v{VERSION}/qdrant-x86_64-pc-windows-msvc.zip"
PROGRAM = Path(__file__).parent / "data" / "qdrant" / "qdrant.exe"
WAYS = 8  # the ways an image can lie; the first is upright


def kill_with_us(proc):
    """Windows ends the server whenever this program ends, even if it crashes."""
    k = ctypes.windll.kernel32; k.CreateJobObjectW.restype = ctypes.c_void_p
    k.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]; k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    handle = k.CreateJobObjectW(None, None); info = (ctypes.c_byte * 144)()  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
    ctypes.c_uint32.from_buffer(info, 16).value = 0x2000  # KILL_ON_JOB_CLOSE
    if not (k.SetInformationJobObject(handle, 9, info, 144) and k.AssignProcessToJobObject(handle, int(proc._handle))):
        proc.kill()
        raise RuntimeError("could not tie Qdrant to this program")
    return handle


def free_ports(n):
    socks = [socket.socket() for _ in range(n)]
    try:
        for s in socks:
            s.bind(("127.0.0.1", 0))
        return [s.getsockname()[1] for s in socks]
    finally:
        for s in socks:
            s.close()


class Store:
    def __init__(self, program, folder, model, dim):
        self.program, self.folder, self.name, self.dim, self.client, self.proc = Path(program), Path(folder), model, dim, None, None

    def alive(self, at):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{at['http']}/readyz", timeout=2) as r:
                return r.status == 200
        except OSError:
            return False

    def start(self):
        """Connects to Qdrant; starts it first unless another window of this program already has."""
        from qdrant_client import QdrantClient, models
        self.m = models
        if self.client and self.alive(self.at):
            return self
        self.client = None; self.folder.mkdir(parents=True, exist_ok=True); note = self.folder / "server.json"
        try:
            self.at = json.loads(note.read_text())
        except (OSError, ValueError):
            self.at = None
        if not self.at or not self.alive(self.at):
            if not self.program.is_file():
                raise ValueError(f"Qdrant is not there: {self.program}. Its place is in Settings.")
            http, grpc = free_ports(2); self.at = dict(http=http, grpc=grpc, key=secrets.token_hex(16)); log = open(self.folder / "qdrant.log", "wb")
            env = {**os.environ, "QDRANT__SERVICE__HOST": "127.0.0.1", "QDRANT__SERVICE__HTTP_PORT": str(http), "QDRANT__SERVICE__GRPC_PORT": str(grpc), "QDRANT__SERVICE__API_KEY": self.at["key"],
                   "QDRANT__SERVICE__ENABLE_CORS": "false", "QDRANT__STORAGE__STORAGE_PATH": str(self.folder / "storage"), "QDRANT__STORAGE__SNAPSHOTS_PATH": str(self.folder / "snapshots"),
                   "QDRANT__TELEMETRY_DISABLED": "true", "QDRANT__LOG_LEVEL": "WARN"}
            self.proc = subprocess.Popen([str(self.program), "--disable-telemetry"], cwd=self.folder, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=0x08000000); self.job = kill_with_us(self.proc); end = time.time() + 60
            while not self.alive(self.at):
                if self.proc.poll() is not None or time.time() > end:
                    self.proc.kill(); raise RuntimeError(f"Qdrant did not start; see {self.folder / 'qdrant.log'}")
                time.sleep(.1)
            note.write_text(json.dumps(self.at))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # it warns about a key without https, which never leaves this PC
            self.client = QdrantClient(host="127.0.0.1", port=self.at["http"], grpc_port=self.at["grpc"], prefer_grpc=True, https=False, api_key=self.at["key"], timeout=600)
        if not self.client.collection_exists(self.name):
            self.client.create_collection(self.name, vectors_config=models.VectorParams(size=self.dim, distance=models.Distance.COSINE, datatype=models.Datatype.FLOAT16, on_disk=True), on_disk_payload=True, hnsw_config=models.HnswConfigDiff(m=0),
                                          optimizers_config=models.OptimizersConfigDiff(default_segment_number=1), wal_config=models.WalConfigDiff(wal_capacity_mb=8))
        return self

    def have(self, ids):
        """Which of these images are already in."""
        return {p.id for s in range(0, len(ids), 2000) for p in self.client.retrieve(self.name, ids[s:s + 2000], with_payload=False, with_vectors=False)}

    def put(self, ids, V):
        """V: (n, 8, dim) as whole numbers from -127 to 127. The upright vector is the point's own; all 8 go along as one block, which loads 10 times as fast as single numbers."""
        for s in range(0, len(ids), 128):
            self.client.upsert(self.name, [self.m.PointStruct(id=int(i), vector=v[0].astype(np.float32).tolist(), payload={"ways": base64.b64encode(np.ascontiguousarray(v)).decode()}) for i, v in zip(ids[s:s + 128], V[s:s + 128])], wait=True)

    def forget(self, ids):
        if ids:
            self.client.delete(self.name, self.m.PointIdsList(points=[int(i) for i in ids]), wait=True)

    def get(self, ids):
        """The vectors of these images, as put() got them. The search itself is done on the GPU, which Qdrant cannot do."""
        V = np.zeros((len(ids), WAYS, self.dim), np.int8)

        def part(s):
            q = ids[s:s + 256]; at = {i: s + n for n, i in enumerate(q)}
            for p in self.client.retrieve(self.name, q, with_payload=True, with_vectors=False):
                V[at[p.id]] = np.frombuffer(base64.b64decode(p.payload["ways"]), np.int8).reshape(WAYS, -1)
        with ThreadPoolExecutor(8) as th:
            list(th.map(part, range(0, len(ids), 256)))
        return V


def download():
    print(f"Downloading Qdrant {VERSION} (33 MB)...", flush=True); data = urllib.request.urlopen(URL, timeout=120).read()
    if hashlib.sha256(data).hexdigest() != SHA:
        sys.exit("The download is damaged, so it was not used. Try again.")
    PROGRAM.parent.mkdir(parents=True, exist_ok=True); PROGRAM.write_bytes(zipfile.ZipFile(io.BytesIO(data)).read("qdrant.exe"))


if __name__ == "__main__" and not PROGRAM.is_file():
    download()
