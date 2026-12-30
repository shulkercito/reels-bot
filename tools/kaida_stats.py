"""Visitas y me gusta de los vídeos de @kaidalowpoly en un JSON público, para el widget del móvil.

Solo lee, no publica nada. El archivo lo puede leer cualquiera: lleva títulos, enlaces y cifras ya públicas.
Si una red falla, se conserva lo último que se leyó de ella.
Uso: python -m tools.kaida_stats salida.json [anterior.json]
"""
import datetime as dt
import json
import os
import re
import sys
import textwrap
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

import requests

USUARIO = "kaidalowpoly"
IG_ID = "17841424207870255"
CANAL = "UCKpC6DPfsd2fHy3lpI3Ks3A"
MAX_VIDEOS = 30
DIAS = 60
COCHES = {"supra": r"\bsupra", "rx7": r"\brx[\s-]?(7|siete)", "charger": r"\bcharger", "ae86": r"\b(ae|hachi)[\s-]?(86|roku)",
          "skyline": r"\b(skyline|r34)", "porsche": r"\b(porsche|gt3)", "nsx": r"\bnsx", "evo": r"\bevo"}
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "m": "http://search.yahoo.com/mrss/"}


def _titulo(texto: str, largo: int = 90) -> str:
    linea = next((x.strip() for x in (texto or "").splitlines() if x.strip()), "")
    return " ".join(p for p in linea.split() if p.lower() != "#shorts")[:largo] or "Sin título"


def _palabras(texto: str) -> set:
    return {p for p in re.findall(r"\w+", texto.lower()) if len(p) >= 5}


def _titulos_ig(redes: dict):
    """Instagram no tiene títulos: se usa el del mismo vídeo en YouTube (mismo día y tema) o la primera frase."""
    for v in redes.get("ig", {}).get("videos", []):
        iguales = [y["titulo"] for y in redes.get("yt", {}).get("videos", [])
                   if y["fecha"] == v["fecha"] and _palabras(y["titulo"]) & _palabras(v["texto"])]
        frase = re.split(r"(?<=[.!?])\s", v["texto"])[0].rstrip(".")
        v["titulo"] = iguales[0] if len(iguales) == 1 else textwrap.shorten(frase, 70, placeholder="…")


def _cuenta_votos(comentarios: list) -> dict:
    """Cuántas personas nombran cada coche. Una por persona (vale su último comentario con un solo coche)."""
    voto = {}
    for c in sorted(comentarios, key=lambda c: c.get("timestamp", "")):
        quien = c.get("username") or (c.get("from") or {}).get("username") or c.get("id")
        texto = (c.get("text") or "").lower()
        coches = [k for k, patron in COCHES.items() if re.search(patron, texto)]
        if quien != USUARIO and len(coches) == 1:
            voto[quien] = coches[0]
    return {k: n for k in COCHES if (n := list(voto.values()).count(k))}


def _votos(medio: dict, pide) -> dict | None:
    """Solo salen cifras: ni nombres ni textos, porque el archivo es público. None si la clave no deja leerlos."""
    if not medio.get("comments_count"):
        return {}
    try:
        return _cuenta_votos(pide(f"{medio['id']}/comments", fields="id,text,username,timestamp", limit=100).get("data", []))
    except RuntimeError as e:
        print(f"::warning::comentarios {medio['id']}: {e}")
        return None


def lee_instagram() -> dict:
    """Reels de la propia cuenta de Kaida, con su clave (secret KAIDA_IG_TOKEN), que solo se usa aquí."""
    token = "".join(os.environ["KAIDA_IG_TOKEN"].split())
    cab = {"Authorization": f"Bearer {token}"}  # en la cabecera, para que no salga en ningún registro

    base = "https://graph.instagram.com" if token.startswith("IG") else "https://graph.facebook.com"

    def pide(ruta, **params):
        d = requests.get(f"{base}/v23.0/{ruta}", params=params, headers=cab, timeout=30).json()
        if "error" in d:
            raise RuntimeError(f"Instagram: {d['error'].get('message')}")
        return d

    cuenta = pide(IG_ID, fields="username,followers_count")
    if cuenta["username"] != USUARIO:
        raise RuntimeError(f"la clave es de {cuenta['username']}, no de {USUARIO}")
    medios = pide(f"{IG_ID}/media", limit=50,
                  fields="id,caption,media_product_type,permalink,timestamp,like_count,comments_count").get("data", [])
    videos = []
    for m in [m for m in medios if m.get("media_product_type") == "REELS"][:MAX_VIDEOS]:
        try:
            visitas = int(pide(f"{m['id']}/insights", metric="views")["data"][0]["values"][0]["value"])
        except (RuntimeError, LookupError) as e:  # sin dato: None, nunca 0
            print(f"::warning::ig {m['id']}: {e}")
            visitas = None
        videos.append({"red": "ig", "id": m["id"], "texto": _titulo(m.get("caption"), 200), "url": m["permalink"],
                       "fecha": m["timestamp"][:10], "visitas": visitas, "likes": m.get("like_count"),
                       "comentarios": m.get("comments_count"), "votos": _votos(m, pide)})
    if videos and all(v["visitas"] is None for v in videos):
        raise RuntimeError("la clave no deja leer las visitas")
    return {"seguidores": cuenta.get("followers_count"), "videos": videos}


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
    _titulos_ig(redes)
    hoy = ahora.astimezone(ZoneInfo("Europe/Madrid")).date().isoformat()
    dias = [d for d in antes.get("dias", []) if d["dia"] != hoy]
    if redes:
        dias.append({"dia": hoy, **{r: d["visitas"] for r, d in redes.items()}})
    seguidores = antes.get("seguidores_ig", [])
    if "ig" in lectores and "ig" not in fallos:
        seguidores = seguidores + [[ahora.isoformat(timespec="minutes"), redes["ig"]["seguidores"]]]
    return {"version": 1, "seguidores_ig": seguidores[-24 * 30:], "actualizado": ahora.isoformat(timespec="seconds"),
            "redes": redes, "dias": dias[-DIAS:]}, fallos


def main():
    salida, anterior = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""
    antes = {}
    if anterior and os.path.exists(anterior):
        with open(anterior, encoding="utf-8") as f:
            antes = json.load(f)
    lectores = {"yt": lee_youtube}
    if os.getenv("KAIDA_IG_TOKEN", "").strip():
        lectores["ig"] = lee_instagram
    else:
        print("::notice::Falta KAIDA_IG_TOKEN: solo se lee YouTube.")
    datos, fallos = junta(antes, lectores, dt.datetime.now(dt.timezone.utc))
    if len(fallos) == len(lectores):
        sys.exit("No se ha podido leer ninguna red: el archivo se queda como estaba.")
    with open(salida, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    print("Leído:", {r: (len(d["videos"]), d["visitas"], d["likes"]) for r, d in datos["redes"].items()})


if __name__ == "__main__":
    main()
