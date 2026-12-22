"""Voz gratis con edge-tts (voces neuronales de Microsoft) + tiempos de cada palabra.

Para que no suene robótico (misma entonación al final de cada frase y el mismo parón de ~1 s entre frases):
- la narración se parte en trozos de 1-2 frases y cada trozo se sintetiza aparte con un tono y una velocidad
  un poco distintos;
- cuando dos frases van en el mismo trozo, el punto intermedio se lee como coma (la voz no "cierra" el tono);
- se recorta el silencio de cada trozo y se unen con pausas cortas y variables (más largas tras una pregunta).
Si algo falla, se usa el método antiguo (todo de una vez) recortando igualmente las pausas largas.
"""
import asyncio
import os
import random
import re
import subprocess
import tempfile
import time
import wave

import base64

import edge_tts
import numpy as np
import requests

import config

SR = 24000
LAST_VOICE = ""  # voz con la que salió el último audio (se guarda en el historial)


async def _synth(text: str, voice: str, out_mp3: str, rate=None, pitch="+0Hz") -> list:
    rate = rate or config.VOICE_RATE
    try:
        com = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    except TypeError:  # versiones antiguas de edge-tts
        com = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    words = []
    with open(out_mp3, "wb") as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                words.append({"word": chunk["text"], "start": start, "end": start + chunk["duration"] / 1e7})
    return words


FALLBACK = {"es": ["es-ES-AlvaroNeural", "es-MX-JorgeNeural", "es-ES-ElviraNeural"],
            "en": ["en-US-AndrewNeural", "en-US-ChristopherNeural", "en-US-AriaNeural"]}


# ---------- utilidades de audio ----------
def _decode(mp3: str) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp3, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32)


def _encode(pcm: np.ndarray, out_mp3: str):
    with tempfile.TemporaryDirectory() as d:
        wav = os.path.join(d, "v.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(np.clip(pcm, -32768, 32767).astype(np.int16).tobytes())
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-c:a", "libmp3lame", "-b:a", "128k", out_mp3],
                       check=True)


def _fade(x: np.ndarray, ms=12) -> np.ndarray:
    n = min(len(x) // 2, int(SR * ms / 1000))
    if n > 0:
        x = x.copy()
        x[:n] *= np.linspace(0, 1, n)
        x[-n:] *= np.linspace(1, 0, n)
    return x


# ---------- troceo del texto ----------
def sentences(text: str) -> list:
    parts = re.split(r"(?<=[.!?…])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def chunks(text: str, rng: random.Random) -> list:
    """Agrupa frases en trozos de 1-2. Dos frases cortas seguidas a menudo van juntas, leídas como una sola."""
    sents, out, i = sentences(text), [], 0
    while i < len(sents):
        s = sents[i]
        nxt = sents[i + 1] if i + 1 < len(sents) else None
        # nunca se junta la primera (el gancho tiene que sonar seco) ni preguntas/exclamaciones
        if (nxt and i > 0 and s.endswith(".") and not s.endswith("...")
                and len(s.split()) + len(nxt.split()) <= 18 and rng.random() < 0.45):
            out.append(s[:-1] + ", " + nxt)  # sin cambiar mayúsculas: los subtítulos salen de aquí
            i += 2
        else:
            out.append(s)
            i += 1
    # las frases de 1-3 palabras leídas solas suenan planas/robóticas: van pegadas a la anterior (con su punto)
    merged = []
    for k, c in enumerate(out):
        if k > 1 and len(c.split()) <= 3:
            merged[-1] = merged[-1] + " " + c
        else:
            merged.append(c)
    return merged


def _gap(chunk: str, rng: random.Random) -> float:
    if chunk.endswith("?"):
        return rng.uniform(0.28, 0.40)
    if chunk.endswith("!"):
        return rng.uniform(0.16, 0.26)
    if chunk.endswith("...") or chunk.endswith("…"):
        return rng.uniform(0.35, 0.5)
    return rng.uniform(0.10, 0.26)


def _synth_varied(text: str, voice: str, out_mp3: str) -> list:
    rng = random.Random(text)
    base = int(re.sub(r"[^\d-]", "", config.VOICE_RATE) or 0)
    parts = chunks(text, rng)
    pcm, words, t = [], [], 0.0
    with tempfile.TemporaryDirectory() as d:
        for k, part in enumerate(parts):
            if k == 0:  # el gancho: un poco más rápido y algo más agudo, con energía
                rate, pitch = base + 4, 2
            else:  # variaciones pequeñas: más allá de esto la voz empieza a sonar artificial
                rate = base + rng.choice([-2, 0, 0, 2, 4])
                pitch = rng.choice([-2, 0, 0, 1, 2])
            if part.endswith("?"):
                pitch += 2
            mp3 = os.path.join(d, f"c{k}.mp3")
            w = asyncio.run(_synth(part, voice, mp3, rate=f"{rate:+d}%", pitch=f"{pitch:+d}Hz"))
            if not w:
                raise RuntimeError(f"trozo sin palabras: {part!r}")
            audio = _decode(mp3)
            a = max(0, int((w[0]["start"] - 0.03) * SR))
            b = min(len(audio), int((w[-1]["end"] + 0.12) * SR))
            seg = _fade(audio[a:b])
            for x in w:
                words.append({"word": x["word"], "start": t + x["start"] - a / SR, "end": t + x["end"] - a / SR})
            pcm.append(seg)
            t += len(seg) / SR
            if k < len(parts) - 1:
                g = _gap(part, rng)
                pcm.append(np.zeros(int(g * SR), dtype=np.float32))
                t += g
    pcm.append(np.zeros(int(0.35 * SR), dtype=np.float32))  # pequeño respiro al final
    _encode(np.concatenate(pcm), out_mp3)
    return words


def _squeeze_pauses(words: list, out_mp3: str, max_gap=0.30) -> list:
    """Método antiguo: recorta los silencios entre palabras que pasen de max_gap."""
    audio = _decode(out_mp3)
    segs, new, cut, pos, prev = [], [], 0.0, 0.0, 0.0
    for x in words:
        gap = x["start"] - prev
        if gap > max_gap:
            mid_a, mid_b = prev + max_gap / 2, x["start"] - max_gap / 2
            segs.append(audio[int(pos * SR):int(mid_a * SR)])
            pos = mid_b
            cut += mid_b - mid_a
        new.append({"word": x["word"], "start": x["start"] - cut, "end": x["end"] - cut})
        prev = x["end"]
    segs.append(audio[int(pos * SR):])
    _encode(np.concatenate(segs), out_mp3)
    return new


# ---------- Gemini TTS: voz de IA que se dirige con instrucciones (cupo gratis ~10 audios/día) ----------
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
GEMINI_STYLE = os.getenv("TTS_STYLE", (
    "Narrador español de España (castellano peninsular, no latino) de vídeos virales de curiosidades. "
    "Habla como un colega que te cuenta un cotilleo increíble: cercano, con energía y ritmo ágil, "
    "sorprendido en los giros, con micro-pausas dramáticas antes del dato clave y la entonación de una "
    "conversación real, nunca de locutor leyendo."))


def _gemini_tts(text: str, voice: str, model: str) -> bytes:
    body = {
        "model": model,
        "input": [{"type": "user_input", "content": [{
            "type": "text", "text": text,
            "annotations": [{"type": "speech_metadata", "style": GEMINI_STYLE}]}]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": voice}]},
    }
    r = requests.post(GEMINI_URL, headers={"x-goog-api-key": config.LLM_API_KEY, "Content-Type": "application/json"},
                      json=body, timeout=180)
    if r.status_code != 200:
        raise RuntimeError(f"{r.status_code}: {r.text[:300]}")
    data = None
    for step in r.json().get("steps", []):
        if step.get("type") == "model_output":
            for c in step.get("content", []):
                if c.get("type") == "audio" and c.get("data"):
                    data = c["data"]
    if not data:
        raise RuntimeError("respuesta sin audio")
    return base64.b64decode(data)


def gemini_text(text: str) -> str:
    """Texto para Gemini: una micro-pausa antes del giro (los '...') y nada más; el estilo hace el resto."""
    return re.sub(r"\s*(\.\.\.|…)\s*", "... <short pause> ", text).strip()


def synth_gemini(text: str, out_mp3: str, voice=None, model=None) -> list:
    from src import align
    voice = voice or config.GEMINI_VOICE
    model = model or config.GEMINI_TTS_MODEL
    wav_bytes = None
    for n in range(2):
        try:
            wav_bytes = _gemini_tts(gemini_text(text), voice, model)
            break
        except Exception as e:
            print(f"[voz] Gemini TTS intento {n + 1} falló: {e}")
            if "429" in str(e) or n == 1:
                raise
            time.sleep(20)
    with tempfile.TemporaryDirectory() as d:
        raw = os.path.join(d, "g.wav")
        with open(raw, "wb") as f:
            f.write(wav_bytes)
        pcm = _decode(raw)
        # recorta silencios largos (>0,45 s) que a veces deja el modelo, sin tocar las pausas naturales
        pcm = _limit_silences(pcm, 0.45)
        wav = os.path.join(d, "clean.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(np.clip(pcm, -32768, 32767).astype(np.int16).tobytes())
        words = align.word_times(text, wav, pcm, SR)
        pcm = np.concatenate([pcm, np.zeros(int(0.3 * SR), dtype=np.float32)])
        _encode(pcm, out_mp3)
    global LAST_VOICE
    LAST_VOICE = f"gemini:{voice}"
    print(f"[voz] Gemini TTS ({model}, {voice}), {len(pcm) / SR:.1f} s")
    return words


def _limit_silences(pcm: np.ndarray, max_s: float) -> np.ndarray:
    frame = int(0.02 * SR)
    n = len(pcm) // frame
    if n == 0:
        return pcm
    rms = np.sqrt(np.mean(pcm[: n * frame].reshape(n, frame) ** 2, axis=1))
    silent = rms < max(rms.max() * 0.02, 30)
    keep = np.ones(n, dtype=bool)
    maxf = int(max_s / 0.02)
    i = 0
    while i < n:
        if silent[i]:
            j = i
            while j < n and silent[j]:
                j += 1
            lim = 3 if i == 0 else maxf  # al principio casi nada de silencio
            if j - i > lim:
                keep[i + lim // 2: j - (lim - lim // 2)] = False
            i = j
        else:
            i += 1
    out = pcm[: n * frame].reshape(n, frame)[keep].ravel()
    return np.concatenate([out, pcm[n * frame:]])


def speed_head(mp3: str, words: list, n: int, limit: float, max_factor=1.18) -> float:
    """Acelera un poco solo las n primeras palabras (el gancho) para que acaben antes de `limit` segundos.
    Cambia el mp3 y los tiempos de `words`. Devuelve el segundo en que acaba el gancho."""
    end = words[n - 1]["end"]
    if end <= limit or n >= len(words):
        return end
    f = min(end / limit, max_factor)
    cut = min((end + words[n]["start"]) / 2, end + 0.15)
    tmp = mp3[:-4] + ".head.mp3"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-filter_complex",
                    f"[0:a]asplit[x][y];[x]atrim=0:{cut:.3f},asetpts=PTS-STARTPTS,atempo={f:.4f}[a];"
                    f"[y]atrim={cut:.3f},asetpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=0:a=1[o]",
                    "-map", "[o]", "-c:a", "libmp3lame", "-b:a", "128k", tmp], check=True)
    os.replace(tmp, mp3)
    gain = cut - cut / f
    for k, w in enumerate(words):
        if k < n:
            w["start"], w["end"] = w["start"] / f, w["end"] / f
        else:
            w["start"], w["end"] = w["start"] - gain, w["end"] - gain
    return words[n - 1]["end"]


def synthesize(text: str, out_mp3: str, engine=None) -> list:
    """Devuelve [{word, start, end}] en segundos. Primero Gemini TTS (si está activado); si falla, edge-tts."""
    engine = engine or config.TTS_ENGINE
    if engine == "gemini" and config.LLM_API_KEY:
        try:
            return synth_gemini(text, out_mp3)
        except Exception as e:
            print(f"[voz] Gemini TTS no disponible ({str(e)[:150]}); uso la voz de Microsoft")
    first = config.VOICES[config.LANGUAGE]
    voices = [first] + [v for v in FALLBACK.get(config.LANGUAGE, []) if v != first]
    if os.getenv("VOICE_VARIED", "1") != "0":
        for voice in voices[:2]:
            try:
                words = _synth_varied(text, voice, out_mp3)
                if words and os.path.getsize(out_mp3) > 2000:
                    global LAST_VOICE
                    LAST_VOICE = f"edge:{voice}"
                    print(f"[voz] {voice}, entonación variada, {len(chunks(text, random.Random(text)))} trozos")
                    return words
            except Exception as e:
                print(f"[voz] entonación variada falló con {voice}: {e}")
                time.sleep(3)
    last = None
    for n, voice in enumerate([first] + voices):  # la voz elegida se intenta dos veces
        try:
            words = asyncio.run(_synth(text, voice, out_mp3))
            if words and os.path.getsize(out_mp3) > 2000:
                if voice != first:
                    print(f"[voz] se ha usado la voz de reserva {voice}")
                try:
                    words = _squeeze_pauses(words, out_mp3)
                except Exception as e:
                    print(f"[voz] no pude recortar pausas: {e}")
                return words
            last = RuntimeError("edge-tts no devolvió audio o tiempos de palabras")
        except Exception as e:
            last = e
        print(f"[voz] intento {n + 1} con {voice} falló: {last}")
        time.sleep(4 * (n + 1))
    raise RuntimeError(f"No se pudo generar la voz: {last}")
