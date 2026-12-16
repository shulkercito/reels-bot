"""Resumen pequeño de las estadísticas para el widget del móvil.

Uso: python -m tools.widget_stats [prev.json]  -> escribe output/widget.json
Lee lo mismo que tools.stats (no publica nada) y guarda solo cifras públicas:
seguidores, visitas por vídeo y un registro diario de totales. Nunca claves ni tokens.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import config
from tools.stats import ig_stats, yt_public, yt_stats

KEEP_DAYS = 35
SHOWN_VIDEOS = 10


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def main():
    prev = {}
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        try:
            with open(sys.argv[1], encoding="utf-8") as f:
                prev = json.load(f)
        except Exception as e:
            print(f"[widget] no pude leer el resumen anterior: {e}")

    with open(config.HISTORY_FILE, encoding="utf-8") as f:
        history = json.load(f)
    hist = [h for h in history if h.get("youtube_id") or h.get("instagram_id")]

    yt_ids = [h["youtube_id"] for h in hist if h.get("youtube_id")]
    yt, chan, yerr = yt_stats(yt_ids)
    if not yt and yt_ids:  # el token de YouTube solo sube vídeos: se leen las páginas públicas
        yt = yt_public(yt_ids)
    ig, acc, ierr = ig_stats([h["instagram_id"] for h in hist if h.get("instagram_id")])
    print("AVISOS:", yerr, "|", ierr)

    videos = []
    for h in hist:
        y, i = yt.get(h.get("youtube_id"), {}), ig.get(h.get("instagram_id"), {})
        videos.append({"date": h.get("date"), "title": h.get("title") or h.get("hook") or "",
                       "series": h.get("series"), "yt_id": h.get("youtube_id"),
                       "yt": _num(y.get("views")), "ig": _num(i.get("views")),
                       "likes": (_num(y.get("likes")) or 0) + (_num(i.get("like_count")) or 0)})

    yt_total = sum(v["yt"] or 0 for v in videos)
    ig_total = sum(v["ig"] or 0 for v in videos)
    followers = _num((acc or {}).get("followers_count"))
    subs = None
    if chan and str(chan.get("subscriberCount", "")).isdigit():
        subs = int(chan["subscriberCount"])

    # Registro diario de totales (hora de España): el widget saca las visitas de cada día por diferencia.
    today = datetime.now(timezone(timedelta(hours=1))).date()
    daily = dict(prev.get("daily") or {})
    if yt or ig:  # solo si hubo datos: un fallo de la API no escribe ceros
        entry = {"yt": yt_total, "ig": ig_total}
        if followers is not None:
            entry["f"] = followers
        if subs is not None:
            entry["s"] = subs
        daily[today.isoformat()] = entry
    cutoff = (today - timedelta(days=KEEP_DAYS)).isoformat()
    daily = {d: v for d, v in sorted(daily.items()) if d >= cutoff}

    week_ago = (today - timedelta(days=7)).isoformat()
    recent = [v for v in videos if (v["date"] or "") >= week_ago]
    best = max(recent, key=lambda v: (v["yt"] or 0) + (v["ig"] or 0), default=None)

    out = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "account": "no.te.lo.explicaron",
        "ig_followers": followers if followers is not None else prev.get("ig_followers"),
        "ig_posts": _num((acc or {}).get("media_count")),
        "yt_subs": subs if subs is not None else prev.get("yt_subs"),
        "yt_views": yt_total if yt else prev.get("yt_views"),
        "ig_views": ig_total if ig else prev.get("ig_views"),
        "count": len(videos),
        "best_week": best,
        "videos": list(reversed(videos))[:SHOWN_VIDEOS],
        "daily": daily,
    }
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    with open(f"{config.OUTPUT_DIR}/widget.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"[widget] {len(videos)} vídeos, YT {yt_total}, IG {ig_total}, seguidores IG {followers}")


if __name__ == "__main__":
    main()
