"""Visitas y me gusta de los vídeos de @kaidalowpoly en un JSON público, para el widget del móvil.

Solo lee, no publica nada. El archivo lo puede leer cualquiera: lleva títulos, enlaces y cifras ya públicas.
Si una red falla, se conserva lo último que se leyó de ella.
Uso: python -m tools.kaida_stats salida.json [anterior.json]
"""
import datetime as dt
import json
import os
import sys
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

import requests

import config

USUARIO = "kaidalowpoly"
CANAL = "UCKpC6DPfsd2fHy3lpI3Ks3A"
MAX_VIDEOS = 30
DIAS = 60
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "m": "http://search.yahoo.com/mrss/"}


def _titulo(texto: str) -> str:
    linea = next((x.strip() for x in (texto or "").splitlines() if x.strip()), "")
    return " ".join(p for p in linea.split() if p.lower() != "#shorts")[:90] or "Sin título"


def lee_instagram() -> dict:
    """Consulta pública de una cuenta profesional (Business Discovery) con la clave de este bot."""
    from src import instagram
    token = instagram._token()
    campos = ("followers_count,media.limit(50){id,caption,media_product_type,permalink,timestamp,"
              "like_count,view_count}")
    r = requests.get(f"{instagram._api_base(token)}/{config.IG_USER_ID}", timeout=30, params={
        "fields": f"business_discovery.username({USUARIO}){{{campos}}}", "access_token": token})
    cuenta = instagram._check(r)["business_discovery"]
    reels = [m for m in cuenta.get("media", {}).get("data", []) if m.get("media_product_type") == "REELS"]
    # sin view_count no hay dato: None, nunca 0
    return {"seguidores": cuenta.get("followers_count"), "videos": [
        {"red": "ig", "id": m["id"], "titulo": _titulo(m.get("caption")), "url": m["permalink"],
         "fecha": m["timestamp"][:10], "visitas": m.get("view_count"), "likes": m.get("like_count")}
        for m in reels[:MAX_VIDEOS]]}


def lee_youtube() -> dict:
    """Lista pública del canal (los 15 últimos vídeos)."""
    r = requests.get("https://www.youtube.com/feeds/videos.xml", params={"channel_id": CANAL}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"YouTube respondió {r.status_code}")
    videos = []
    for e in ET.fromstring(r.content).findall("a:entry", NS):
        vid = e.findtext("yt:videoId", namespaces=NS)
        com = e.find("m:group/m:community", NS)
        visitas = com.find("m:statistics", NS) if com is not None else None
        likes = com.find("m:starRating", NS) if com is not None else None
        videos.append({"red": "yt", "id": vid, "titulo": _titulo(e.findtext("a:title", namespaces=NS)),
                       "url": f"https://www.youtube.com/shorts/{vid}",
                       "fecha": e.findtext("a:published", namespaces=NS)[:10],
                       "visitas": int(visitas.get("views")) if visitas is not None else None,
                       "likes": int(likes.get("count")) if likes is not None else None})
    return {"seguidores": None, "videos": videos}


def _suma(videos, campo):
    return sum(v[campo] or 0 for v in videos)


def junta(antes: dict, lectores: dict, ahora: dt.datetime) -> tuple:
    redes, fallos = dict(antes.get("redes", {})), []
    for red, lee in lectores.items():
        try:
            datos = lee()
            redes[red] = {**datos, "leido": ahora.isoformat(timespec="seconds"),
                          "visitas": _suma(datos["videos"], "visitas"), "likes": _suma(datos["videos"], "likes")}
        except Exception as e:  # una red caída no debe borrar la otra
            fallos.append(red)
            print(f"::warning::{red}: {type(e).__name__}: {e}")
    hoy = ahora.astimezone(ZoneInfo("Europe/Madrid")).date().isoformat()
    dias = [d for d in antes.get("dias", []) if d["dia"] != hoy]
    if redes:
        dias.append({"dia": hoy, **{r: d["visitas"] for r, d in redes.items()}})
    return {"version": 1, "actualizado": ahora.isoformat(timespec="seconds"),
            "redes": redes, "dias": dias[-DIAS:]}, fallos


def main():
    salida, anterior = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""
    antes = {}
    if anterior and os.path.exists(anterior):
        with open(anterior, encoding="utf-8") as f:
            antes = json.load(f)
    lectores = {"ig": lee_instagram, "yt": lee_youtube}
    datos, fallos = junta(antes, lectores, dt.datetime.now(dt.timezone.utc))
    if len(fallos) == len(lectores):
        sys.exit("No se ha podido leer ninguna red: el archivo se queda como estaba.")
    with open(salida, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    print("Leído:", {r: (len(d["videos"]), d["visitas"], d["likes"]) for r, d in datos["redes"].items()})


if __name__ == "__main__":
    main()
