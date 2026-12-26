"""Graba el vídeo de Kaida fotograma a fotograma con Chrome sin pantalla.

Uso: python -m kaida.render plan.json voz.mp3 salida.mp4 [--fotos 1.5,8,20]
"""
import base64
import functools
import glob
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ProcessPoolExecutor

MOTOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "motor")


def _servidor(plan):
    class H(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/plan.json":
                b = open(plan, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
            else:
                super().do_GET()

        def log_message(self, *a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=MOTOR))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_address[1]


def _chrome():
    for c in ("google-chrome", "chromium", "chromium-browser"):
        if shutil.which(c):
            return shutil.which(c)
    return None


def _graba(plan, frames, uno):
    """uno(i, jpg) recibe cada fotograma."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=_chrome(), args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        g = b.new_page()
        err = []
        g.on("pageerror", lambda e: err.append(str(e)))
        g.goto(f"http://127.0.0.1:{_servidor(plan)}/film.html")
        try:
            g.wait_for_function("window.ok", timeout=240000)
        except Exception as e:
            raise RuntimeError(f"el motor no arranca: {err or e}")
        for i in (frames if frames is not None else range(g.evaluate("total"))):
            uno(i, base64.b64decode(g.evaluate("f=>cuadro(f)", i).split(",")[1]))
        b.close()


def _tramo(a):
    plan, ini, fin, out = a
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", "30", "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p", out],
                          stdin=subprocess.PIPE)
    _graba(plan, range(ini, fin), lambda i, j: ff.stdin.write(j))
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError("ffmpeg ha fallado")
    return out


def fotos(plan, segundos, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    fs = [int(s * 30) for s in segundos]
    _graba(plan, fs, lambda i, j: open(os.path.join(carpeta, f"{i:05d}.jpg"), "wb").write(j))


def video(plan, voz, salida, musica=None, vol=0.10):
    n = int(json.load(open(plan, encoding="utf-8"))["dur"] * 30 + 0.999)
    k = max(1, min(4, os.cpu_count() or 1))
    cortes = [n * i // k for i in range(k + 1)]
    tr = [(plan, cortes[i], cortes[i + 1], f"{salida}.{i}.mp4") for i in range(k)]
    with ProcessPoolExecutor(k) as ex:
        partes = list(ex.map(_tramo, tr))
    lista = salida + ".txt"
    with open(lista, "w") as f:
        f.writelines(f"file '{os.path.abspath(p)}'\n" for p in partes)
    ent = ["-f", "concat", "-safe", "0", "-i", lista, "-i", voz]
    fil = "[1:a]loudnorm=I=-15:TP=-1.5:LRA=11,apad[a]"
    if musica:
        ent += ["-stream_loop", "-1", "-i", musica]
        fil = f"[1:a]loudnorm=I=-15:TP=-1.5:LRA=11,apad[v];[2:a]volume={vol}[m];[v][m]amix=inputs=2:duration=first:normalize=0[a]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *ent, "-filter_complex", fil, "-map", "0:v", "-map", "[a]",
                    "-t", f"{n / 30:.3f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
                    "-movflags", "+faststart", salida], check=True)
    for p in partes + [lista]:
        os.remove(p)
    return salida


if __name__ == "__main__":
    if "--fotos" in sys.argv:
        fotos(sys.argv[1], [float(x) for x in sys.argv[sys.argv.index("--fotos") + 1].split(",")], sys.argv[sys.argv.index("--fotos") + 2])
    else:
        mus = sorted(glob.glob("assets/music/*.mp3"))
        video(sys.argv[1], sys.argv[2], sys.argv[3], mus[-1] if mus else None)
