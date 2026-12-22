"""Bot de Reels de curiosidades: guion -> voz -> imágenes -> montaje -> Instagram.

Uso:
  python main.py              # genera el vídeo y lo publica (si PUBLISH=true)
  python main.py --no-publish # solo genera el vídeo en output/
  python main.py --demo       # prueba offline del montaje, sin APIs
"""
import argparse
import datetime as dt
import json
import os
import sys
import time

import config
from src import render, subtitles


def load_history() -> list:
    if os.path.exists(config.HISTORY_FILE):
        with open(config.HISTORY_FILE, encoding="utf-8") as f:
            return json.load(f)
    return []


def save_history(history: list):
    with open(config.HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def build_caption(script: dict) -> str:
    tags = " ".join(t if t.startswith("#") else f"#{t}" for t in script.get("hashtags", [])[:12])
    head = f"{script['series_label']} · " if script.get("series_label") else ""
    return f"{head}{script['caption']}\n\n{tags}".strip()


def assign_series(script: dict, history: list):
    """Cada temática es una serie fija con su número de episodio ("Mitos falsos #12")."""
    name = config.FORCE_SERIES or config.SERIES.get(script.get("category", ""))
    if not name:
        return
    # solo cuentan los vídeos que llegaron a publicarse (las pruebas no gastan número)
    ep = 1 + sum(1 for h in history if h.get("series") == name and (h.get("instagram_id") or h.get("youtube_id")))
    script["series"], script["episode"] = name, ep
    script["series_label"] = f"{name} #{ep}"


def pick_duration(history: list) -> str:
    """Duración del vídeo: fija ("corto"/"medio") o, con "ab", la contraria a la del último vídeo publicado,
    para comparar las dos con las estadísticas."""
    mode = config.DURATION_MODE
    if mode in config.DURATIONS:
        return mode
    published = [h for h in history if h.get("duration_mode") and (h.get("instagram_id") or h.get("youtube_id"))]
    last = published[-1]["duration_mode"] if published else "medio"
    return "corto" if last == "medio" else "medio"


def pick_voice(history: list) -> str:
    """Turna las voces de Gemini: la menos usada hasta ahora (para compararlas con datos)."""
    voices = config.GEMINI_VOICES or [config.GEMINI_VOICE]
    used = [h.get("voice", "") for h in history if (h.get("instagram_id") or h.get("youtube_id"))]
    count = {v: sum(1 for u in used if u == f"gemini:{v}") for v in voices}
    last = used[-1].split(":")[-1] if used else ""
    return min(voices, key=lambda v: (count[v], v == last, voices.index(v)))


def apply_duration(mode: str):
    d = config.DURATIONS[mode]
    config.TARGET_WORDS, config.TARGET_SCENES = d["words"], d["scenes"]
    config.FAST = mode == "rapido"
    config.MIN_WORDS_FACTOR = 0.8 if config.FAST else 0.9  # que no salga mucho más corto de lo buscado
    print(f"[duración] versión {mode} ({d['label']}, {d['words'][0]}-{d['words'][1]} palabras)")


def make_video(script: dict, work: str, demo=False) -> str:
    narration = " ".join(s["text"].strip() for s in script["scenes"])
    voice = f"{work}/voice.mp3"

    style = script.get("style", config.VISUAL_STYLE)
    animated = style == "animado"

    if demo:
        from tests.demo import fake_tts, fake_images
        words = fake_tts(narration, voice)
        images = None if animated else fake_images(len(script["scenes"]), work)
    else:
        from src import tts
        print("[voz] sintetizando…")
        words = tts.synthesize(narration, voice)
        if config.FAST:
            words = quick_hook(script, words, voice)
        # la voz devuelve las palabras sin puntuación: se recupera para que un subtítulo no junte dos frases
        plain = " ".join(s["text"].strip() for s in script["scenes"]).split()
        if len(plain) == len(words):
            words = [{**w, "word": p} for w, p in zip(words, plain)]
        images = None
        if not animated:
            from src import images as img_mod
            print("[imágenes] generando…")
            images = img_mod.generate([s["image_prompt"] for s in script["scenes"]], work, style=style)

    total = render.audio_duration(voice)
    durations = render.scene_timings(script["scenes"], words, total)
    ass = f"{work}/subs.ass"
    # en la animación los subtítulos van abajo, debajo de los personajes
    subtitles.build_ass(words, ass, y_frac=0.745 if animated else 0.62)

    out = f"{config.OUTPUT_DIR}/reel_{dt.datetime.now():%Y%m%d_%H%M}.mp4"
    print(f"[montaje] {len(script['scenes'])} escenas, {total:.1f} s, estilo {style}…")
    if animated:
        render.render_animated(script["scenes"], durations, voice, ass, out, work,
                               hook=script.get("hook_title", ""), hook_word=script.get("hook_word", ""),
                               series=(script.get("series_label") or "").upper())
    else:
        render.render(images, durations, voice, ass, out, work, style=style)
    script["seconds"] = round(total, 1)
    if not demo:
        script["voice"] = tts.LAST_VOICE
    return out


def quick_hook(script: dict, words: list, voice: str) -> list:
    """El gancho hablado tiene que acabar antes de HOOK_MAX_SECONDS: se acelera un pelín y, si no basta, se acorta."""
    from src import script_gen, tts
    lim = config.HOOK_MAX_SECONDS
    for n in range(3):
        k = min(len(script["scenes"][0]["text"].split()), len(words) - 1)
        if words[k - 1]["end"] <= lim * 1.18 or n == 2 or not script_gen.shorter_hook(script):
            break
        words = tts.synthesize(" ".join(s["text"].strip() for s in script["scenes"]), voice)
    before = words[k - 1]["end"]
    end = tts.speed_head(voice, words, k, lim)
    script["hook_seconds"] = round(end, 2)
    print(f"[gancho] '{script['scenes'][0]['text']}' acaba en {end:.2f} s (sin ajustar: {before:.2f} s, límite {lim} s)")
    return words


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-publish", action="store_true")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    work = f"{config.OUTPUT_DIR}/work"
    os.makedirs(work, exist_ok=True)
    history = load_history()

    if args.demo:
        from tests.demo import DEMO_SCRIPT as script
    else:
        from src import script_gen
        script_mode = pick_duration(history)
        apply_duration(script_mode)
        print("[guion] generando…")
        script = script_gen.generate(history)
        script["duration_mode"] = script_mode
        config.GEMINI_VOICE = pick_voice(history)
        print(f"[voz] voz elegida para este vídeo: {config.GEMINI_VOICE}")
    print(f"[guion] {script['category']} -> {script['topic']}")

    assign_series(script, history)
    rejected = []
    while True:
        try:
            mp4 = make_video(script, work, demo=args.demo)
            break
        except Exception as e:
            if type(e).__name__ != "RejectedScript" or len(rejected) >= 2:
                raise
            rejected.append(script["topic"])
            print(f"[guion] descartado después de la voz por datos falsos ({script['topic']}); empiezo con otro")
            script = script_gen.generate(history, rejected)
            script["duration_mode"] = script_mode
            print(f"[guion] {script['category']} -> {script['topic']}")
            assign_series(script, history)
    caption = build_caption(script)
    with open(f"{config.OUTPUT_DIR}/caption.txt", "w", encoding="utf-8") as f:
        f.write(caption)
    print(f"[ok] vídeo: {mp4}")

    entry = {"date": dt.date.today().isoformat(), "category": script["category"],
             "style": script.get("style"), "series": script.get("series"), "episode": script.get("episode"),
             "hook": script.get("hook_title"), "first_line": script["scenes"][0]["text"] if script.get("scenes") else "",
             "duration_mode": script.get("duration_mode"), "seconds": script.get("seconds"),
             "voice": script.get("voice", ""), "hook_seconds": script.get("hook_seconds"), "look": script.get("look", ""),
             "topic": script["topic"], "title": script["title"]}

    publish = not args.no_publish and not args.demo and os.getenv("PUBLISH", "false").lower() == "true"
    errors = []
    if publish:
        from src import youtube
        # cada red va por separado: si una falla, la otra se publica igual
        if os.getenv("IG_ACCESS_TOKEN"):
            from src import hosting, instagram
            tag = f"reel-{dt.datetime.now():%Y%m%d-%H%M%S}"
            # 1º subida directa del archivo; si Instagram no lo procesa, se reexporta con
            # ajustes "ultra seguros" y se reintenta (directa y por enlace)
            attempts = [("directa", "original"), ("directa", "seguro"), ("github", "seguro")]
            safe_mp4 = None
            last_err = None
            for n, (how, version) in enumerate(attempts):
                try:
                    f = mp4
                    if version == "seguro":
                        if safe_mp4 is None:
                            safe_mp4 = render.safe_copy(mp4)
                            print(f"[instagram] reexportado en modo seguro: {safe_mp4}")
                        f = safe_mp4
                    if how == "directa":
                        entry["instagram_id"] = instagram.publish_reel_file(f, caption)
                    else:
                        url = hosting.via_github_release(f, f"{tag}-{n}")
                        print(f"[hosting] {url}")
                        entry["instagram_id"] = instagram.publish_reel(url, caption)
                    print(f"[instagram] OK con el vídeo {version}")
                    last_err = None
                    break
                except Exception as e:
                    last_err = e
                    print(f"[instagram] intento {n + 1} ({how}, vídeo {version}) falló: {e}")
                    time.sleep(20)
            if last_err:
                errors.append(f"Instagram: {last_err}")
                print(f"[instagram] ERROR: {last_err}")
        if youtube.enabled():
            try:
                entry["youtube_id"] = youtube.upload_short(mp4, script["title"], caption, script.get("hashtags", []))
            except Exception as e:
                errors.append(f"YouTube: {e}")
                print(f"[youtube] ERROR: {e}")
        else:
            print("[youtube] sin configurar (faltan YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN)")
    else:
        print("[publicar] desactivado (PUBLISH!=true): el vídeo queda en output/")

    if not args.demo:
        history.append(entry)
        save_history(history)

    from src import notify
    if publish:
        notify.published(script, mp4, entry, errors)  # te llega el vídeo con los enlaces (y avisos si algo falló)
    elif not args.demo:
        notify.generated(script, mp4)
    if errors:  # la ejecución sale en rojo para que te enteres
        raise AlreadyNotified(" | ".join(errors))


class AlreadyNotified(RuntimeError):
    """Error que ya se ha avisado al móvil junto con el vídeo."""


if __name__ == "__main__":
    try:
        main()
    except AlreadyNotified as e:
        print(f"[error] {e}", file=sys.stderr)
        raise
    except Exception as e:
        print(f"[error] {e}", file=sys.stderr)
        from src import notify
        notify.failed(f"{type(e).__name__}: {e}")
        raise
