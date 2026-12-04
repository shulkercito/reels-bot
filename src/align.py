"""Tiempos de cada palabra para una voz que no los da (Gemini TTS).

Se transcribe el audio con Whisper (faster-whisper, gratis, en CPU) y se casan sus palabras con las del guion:
los subtítulos usan SIEMPRE el texto del guion (bien escrito) y Whisper solo aporta CUÁNDO se dice cada palabra.
Si Whisper no está disponible, se reparte el tiempo hablado de forma proporcional a la longitud de las palabras.
"""
import difflib
import re
import unicodedata

import numpy as np

_MODEL = None


def norm(w: str) -> str:
    w = unicodedata.normalize("NFD", w.lower())
    w = "".join(c for c in w if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ]", "", w)


def script_tokens(text: str) -> list:
    """Palabras del guion tal y como salen en pantalla (sin signos de puntuación sueltos ni etiquetas <...>)."""
    text = re.sub(r"<[^>]*>", " ", text)
    out = []
    for t in text.split():
        clean = t.strip(".,;:!?¡¿…\"'()«»—-")
        if clean:
            out.append(clean)
    return out


def whisper_words(wav: str, lang="es") -> list:
    global _MODEL
    from faster_whisper import WhisperModel
    if _MODEL is None:
        _MODEL = WhisperModel("base", device="cpu", compute_type="int8")
    import subprocess
    # se le pasa el audio ya decodificado (16 kHz) para no depender de PyAV, que a veces choca de versión
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         check=True, capture_output=True).stdout
    audio = np.frombuffer(raw, dtype=np.float32)
    segs, _ = _MODEL.transcribe(audio, language=lang, word_timestamps=True, beam_size=1, vad_filter=False)
    words = []
    for s in segs:
        for w in s.words or []:
            words.append({"word": w.word.strip(), "start": float(w.start), "end": float(w.end)})
    return words


def match(tokens: list, heard: list) -> list:
    """Asigna start/end a cada palabra del guion usando las palabras que oyó Whisper."""
    a = [norm(t) for t in tokens]
    b = [norm(w["word"]) for w in heard]
    times = [None] * len(tokens)
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = (heard[j1 + k]["start"], heard[j1 + k]["end"])
        elif tag == "replace" and j2 > j1:
            # p. ej. "1889" (guion) frente a "mil ochocientos ochenta y nueve" (oído): reparte el tramo
            s, e = heard[j1]["start"], heard[j2 - 1]["end"]
            lens = [max(len(x), 1) for x in a[i1:i2]]
            tot, acc = sum(lens), 0
            for k, L in enumerate(lens):
                times[i1 + k] = (s + (e - s) * acc / tot, s + (e - s) * (acc + L) / tot)
                acc += L
    return _fill(tokens, times, heard[-1]["end"] if heard else None)


def _fill(tokens, times, end_hint):
    """Rellena las palabras sin tiempo interpolando entre las vecinas que sí lo tienen."""
    n = len(tokens)
    if all(t is None for t in times):
        raise ValueError("ninguna palabra casada")
    i = 0
    while i < n:
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < n and times[j] is None:
            j += 1
        left = times[i - 1][1] if i > 0 else max(0.0, times[j][0] - 0.3 * (j - i))
        right = times[j][0] if j < n else (end_hint or left) + 0.3 * (j - i) * (0 if end_hint else 1)
        if right <= left:
            right = left + 0.25 * (j - i)
        lens = [max(len(norm(t)), 1) for t in tokens[i:j]]
        tot, acc = sum(lens), 0
        for k, L in enumerate(lens):
            times[i + k] = (left + (right - left) * acc / tot, left + (right - left) * (acc + L) / tot)
            acc += L
        i = j
    out, prev = [], 0.0
    for t, (s, e) in zip(tokens, times):
        s = max(s, prev)
        e = max(e, s + 0.05)
        out.append({"word": t, "start": round(s, 3), "end": round(e, 3)})
        prev = s
    return out


def proportional(tokens: list, pcm: np.ndarray, sr: int) -> list:
    """Sin Whisper: reparte el tramo con voz (sin silencio inicial/final) según la longitud de las palabras."""
    env = np.abs(pcm)
    thr = max(env.max() * 0.05, 1)
    idx = np.nonzero(env > thr)[0]
    s, e = (idx[0] / sr, idx[-1] / sr) if len(idx) else (0.0, len(pcm) / sr)
    lens = [max(len(norm(t)), 1) + 1 for t in tokens]
    tot, acc, out = sum(lens), 0, []
    for t, L in zip(tokens, lens):
        out.append({"word": t, "start": float(s + (e - s) * acc / tot), "end": float(s + (e - s) * (acc + L - 1) / tot)})
        acc += L
    return out


def match_ratio(tokens: list, heard: list) -> float:
    a = [norm(t) for t in tokens]
    b = [norm(w["word"]) for w in heard]
    m = sum(x.size for x in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_matching_blocks())
    return m / max(len(a), 1)


def word_times(text: str, wav: str, pcm: np.ndarray, sr: int, min_ratio=0.6) -> list:
    """Devuelve [{word,start,end}] con las palabras del guion. Lanza ValueError si el audio no dice el guion."""
    tokens = script_tokens(text)
    try:
        heard = whisper_words(wav)
    except Exception as e:
        print(f"[voz] sin Whisper ({e}); reparto proporcional de tiempos")
        return proportional(tokens, pcm, sr)
    r = match_ratio(tokens, heard)
    print(f"[voz] Whisper reconoce el {r:.0%} del guion ({len(heard)} palabras oídas, {len(tokens)} escritas)")
    if r < min_ratio:
        raise ValueError(f"el audio no coincide con el guion ({r:.0%})")
    return match(tokens, heard)
