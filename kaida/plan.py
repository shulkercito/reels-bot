"""Convierte un guion + su voz (con los tiempos de cada palabra) en el plan que dibuja el motor."""
import re
import subprocess

import numpy as np

from src import align


def boca(audio):
    """Apertura de la boca (0-1) en cada fotograma, según el volumen de la voz."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-f", "f32le", "-ac", "1", "-ar", "15000", "-"],
                         check=True, capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    n = len(x) // 500
    r = np.sqrt((x[: n * 500].reshape(n, 500) ** 2).mean(1))
    r = np.clip(r / (np.percentile(r, 95) + 1e-6), 0, 1)
    return [round(float(v), 2) for v in r], len(x) / 15000


def crea(guion, palabras, audio):
    amp, dur = boca(audio)
    esc, i = [], 0
    for e in guion["escenas"]:
        n = len(align.script_tokens(e["frase"]))
        esc.append({**e, "_p": palabras[i:i + n]})
        i += n
    dur = min(dur + 0.25, palabras[-1]["end"] + 0.6)
    subs = []
    for k, e in enumerate(esc):
        p = e.pop("_p")
        e["ini"] = 0 if k == 0 else esc[k - 1]["fin"]
        sig = esc[k + 1]["_p"][0]["start"] if k + 1 < len(esc) else None
        e["fin"] = round(max(p[-1]["end"] - .05, sig - .1), 3) if sig else round(dur + 1, 3)
        D = e.get("dato") or {}
        r = e.get("rotulo") or " ".join(map(str, [D.get("unidad", ""), *(D.get("a") or [])]))
        e["rot"] = e["ini"] + .15
        if r and D.get("tipo") != "lista":  # el rótulo sale cuando se dice su primera palabra; si no se dice, al empezar
            c = [w["start"] for w in p if align.norm(w["word"]) and align.norm(w["word"]) in {align.norm(q) for q in r.split() if len(q) > 3}]
            e["rot"] = round((c or [e["ini"] + .15])[0] - .05, 3)
        # subtítulos de 2-4 palabras, sin mezclar frases
        vis = [q for q in re.sub(r"<[^>]*>", " ", e["frase"]).split() if align.script_tokens(q)]
        g = []
        for w, q in zip(p, vis):
            g.append({"w": q, "a": round(w["start"], 3), "e": w["end"]})
            if len(g) == 4 or re.search(r"[.!?…:]$", q) or sum(len(x["w"]) + 1 for x in g) > 17:
                subs.append(g)
                g = []
        if g:
            subs.append(g)
    out = []
    for j, g in enumerate(subs):
        b = subs[j + 1][0]["a"] if j + 1 < len(subs) else dur
        out.append({"a": g[0]["a"], "b": round(min(b, g[-1]["e"] + .5), 3), "p": [{"w": x["w"], "a": x["a"]} for x in g]})
    return {"gancho": guion["gancho"], "escenas": esc, "subs": out, "boca": amp, "dur": round(dur, 3)}
