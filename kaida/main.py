"""Vídeo de Kaida de principio a fin: guion, revisión de datos, voz, animación y (si se activa) publicación.

  python -m kaida.main                        crea un vídeo nuevo en output/
  python -m kaida.main --guion archivo.json   usa un guion ya escrito
Publica solo con KAIDA_PUBLISH=true, y solo en las cuentas de Kaida (los secretos KAIDA_*).
"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import os

import config
from src import align, notify, tts

from kaida import guion as gu
from kaida import plan, render

HISTORIAL = "kaida/historial.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--guion")
    a = ap.parse_args()
    os.makedirs("output", exist_ok=True)
    hist = json.load(open(HISTORIAL, encoding="utf-8")) if os.path.exists(HISTORIAL) else []
    g = json.load(open(a.guion, encoding="utf-8")) if a.guion else gu.crea(hist)
    print(json.dumps(g, ensure_ascii=False, indent=1))

    voz = "output/voz.mp3"
    tts.GEMINI_STYLE = gu.ESTILO
    # solo Leda: si falla no se cambia de voz, se deja para la siguiente ejecución
    pal = tts.synth_gemini(" ".join(e["frase"] for e in g["escenas"]), voz, voice=os.getenv("KAIDA_VOZ", "Leda"))
    assert len(pal) == sum(len(align.script_tokens(e["frase"])) for e in g["escenas"]), "palabras y guion no cuadran"
    json.dump(plan.crea(g, pal, voz), open("output/plan.json", "w", encoding="utf-8"), ensure_ascii=False)

    mus = sorted(glob.glob("assets/music/*.mp3"))
    m = mus[int(hashlib.md5(g["gancho"].encode()).hexdigest(), 16) % len(mus)] if mus else None
    mp4 = f"output/kaida_{dt.datetime.now():%Y%m%d_%H%M}.mp4"
    render.video("output/plan.json", voz, mp4, m)

    tags = [t if t.startswith("#") else "#" + t for t in g.get("hashtags", [])][:5]
    pie = "\n\n".join(x for x in (g.get("caption", ""), gu.creditos(g), " ".join(tags)) if x)
    open("output/caption.txt", "w", encoding="utf-8").write(f"{g.get('title', g['gancho'])}\n\n{pie}\n")
    print(f"[vídeo] {mp4}\n{pie}")

    if os.getenv("KAIDA_PUBLISH", "").lower() != "true" or a.guion:
        print("[publicar] desactivado: el vídeo queda en output/")
        return
    ent, err = {"date": f"{dt.date.today()}", "topic": g.get("topic"), "title": g.get("title"), "gancho": g["gancho"]}, []
    if config.IG_USER_ID and config.IG_ACCESS_TOKEN:
        from src import hosting, instagram
        try:
            if instagram._token().startswith("EAA"):
                ent["instagram_id"] = instagram.publish_reel_file(mp4, pie)
            else:
                ent["instagram_id"] = instagram.publish_reel(hosting.upload(mp4, f"kaida-{dt.datetime.now():%Y%m%d%H%M}"), pie)
        except Exception as e:
            err.append(f"Instagram: {e}")
    from src import youtube
    if youtube.enabled():
        try:
            ent["youtube_id"] = youtube.upload_short(mp4, g["title"], pie, tags)
        except Exception as e:
            err.append(f"YouTube: {e}")
    if ent.get("instagram_id") or ent.get("youtube_id"):
        json.dump(hist + [ent], open(HISTORIAL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    elif not err:
        err.append("no hay ninguna cuenta de Kaida configurada")
    if err:
        raise RuntimeError(" | ".join(err))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        notify.failed(f"Kaida: {type(e).__name__}: {e}")
        raise
