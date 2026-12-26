"""Voz de Vega (prueba): graba un guion entero con varias voces de Gemini TTS y guarda el audio en vega/.

Uso: python -m tools.vega_voz vega/alerones.json
Cada voz gasta 1 audio del cupo gratis diario (~10). No publica nada ni toca el historial.
"""
import json
import os
import subprocess
import sys
import tempfile
import time

from src import tts


def main():
    path = sys.argv[1]
    g = json.load(open(path, encoding="utf-8"))
    text = " <long pause>\n\n".join(g["frases"])
    tts.GEMINI_STYLE = g["estilo"]
    base, ok = os.path.splitext(path)[0], 0
    for i, voz in enumerate(g["voces"]):
        out = f"{base}_{voz}.flac"
        if os.path.exists(out):
            continue
        if i:
            time.sleep(25)  # el cupo gratis permite ~3 audios por minuto
        try:
            audio = tts._gemini_tts(text, voz, tts.config.GEMINI_TTS_MODEL)
        except Exception as e:
            print(f"[{voz}] falló: {e}")
            if "429" in str(e):
                break
            continue
        with tempfile.NamedTemporaryFile(suffix=".wav") as f:
            f.write(audio)
            f.flush()
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f.name, "-ac", "1", out], check=True)
        ok += 1
        print(f"[{voz}] guardada en {out}")
    if not ok and not all(os.path.exists(f"{base}_{v}.flac") for v in g["voces"]):
        sys.exit("No se grabó ninguna voz")


if __name__ == "__main__":
    main()
