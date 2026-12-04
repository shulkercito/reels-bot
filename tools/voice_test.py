"""Prueba de voces: genera el mismo texto con varias voces de Gemini TTS (y la de Microsoft) y lo manda a Discord.

Uso: python -m tools.voice_test "Puck,Fenrir,Sadachbia,Achird"
Cada voz gasta 1 audio del cupo gratis diario de Gemini TTS (unos 10 al día).
"""
import os
import sys
import time

import config
from src import notify, tts

TEXT = ("En Suiza es delito tener una sola cobaya. Y no, no es broma. La ley dice que son animales sociales, "
        "así que si se te muere una... tienes un problema. ¿Y sabes qué hacen los suizos? ¡Alquilan una cobaya! "
        "Existe un negocio solo para eso, y funciona de maravilla.")


def send(path, label):
    print(label)
    if notify.DISCORD:
        with open(path, "rb") as f:
            notify._post(notify.DISCORD, data={"payload_json": '{"content": "' + label.replace('"', "'") + '"}'},
                         files={"file": (os.path.basename(path), f, "audio/mpeg")})


def main():
    voices = [v.strip() for v in (sys.argv[1] if len(sys.argv) > 1 else "Puck,Fenrir,Sadachbia,Achird").split(",") if v.strip()]
    os.makedirs("output", exist_ok=True)
    notify.message(f"🎙️ **Prueba de voces** — mismo texto con {len(voices)} voces de Gemini + la actual de Microsoft")
    mp3 = "output/0_microsoft_actual.mp3"
    tts.synthesize(TEXT, mp3, engine="edge")
    send(mp3, "0 · Voz actual (Microsoft Álvaro)")
    for i, v in enumerate(voices, 1):
        if i > 1:
            time.sleep(22)  # el cupo gratis permite ~3 audios por minuto
        mp3 = f"output/{i}_{v}.mp3"
        try:
            words = tts.synth_gemini(TEXT, mp3, voice=v)
            send(mp3, f"{i} · Gemini **{v}** ({len(words)} palabras sincronizadas)")
        except Exception as e:
            notify.message(f"{i} · Gemini {v}: falló — {str(e)[:300]}")
            print(f"[{v}] falló: {e}")
            if "429" in str(e):
                break


if __name__ == "__main__":
    main()
