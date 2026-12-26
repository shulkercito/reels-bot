"""Guion de Kaida: la IA elige tema, frases y escenas SOLO con lo que el motor sabe dibujar."""
import json
import re

import config
from src import script_gen

COCHES = {"supra": "Toyota Supra MK4", "skyline": "Nissan Skyline R34", "r35": "Nissan GT-R R35", "nsx": "Honda NSX de 1990",
          "civic": "Honda Civic Type R de 1998", "s14": "Nissan Silvia S14 (200SX)", "supra2": "Toyota GR Supra (la nueva)"}
CON_INTERIOR = ["supra", "nsx", "civic", "s14"]  # en estos se ve a Kaida conduciendo
MUNDOS = {"tokio": "calle de neones", "madrid": "Gran Vía de noche", "leon": "plaza con la Catedral de León", "paris": "con la Torre Eiffel",
          "nuevayork": "avenida con rascacielos", "londres": "con el Big Ben", "roma": "con el Coliseo", "sanfrancisco": "Golden Gate",
          "puerto": "puerto de montaña", "autopista": "de noche", "tunel": "luces naranjas", "circuito": "recta de meta",
          "costa": "carretera junto al mar", "meseta": "recta entre campos", "garaje": "parking subterráneo", "gasolinera": "de noche"}
RECTOS = ["madrid", "paris", "nuevayork", "tokio", "londres", "sanfrancisco", "autopista", "tunel", "circuito", "meseta"]
TALLER = ["garaje", "circuito", "tokio", "gasolinera", "meseta"]
PIEZAS = {"turbo": "turbo", "linea4": "motor de 4 en línea", "linea6": "motor de 6 en línea", "v8": "motor V8", "rotativo": "motor rotativo",
          "piston": "pistón y biela", "ciguenal": "cigüeñal", "freno": "disco y pinza de freno", "suspension": "muelle y amortiguador",
          "cambio": "caja de cambios", "diferencial": "diferencial", "escape": "línea de escape", "radiador": "radiador e intercooler",
          "rueda": "neumático y llanta", "slick": "neumático de carreras sin dibujo", "volante": "volante", "baquet": "asiento baquet",
          "aleron": "alerón", "embrague": "embrague", "bujia": "bujía"}
POSES = {"cruzada": "brazos cruzados", "senalar": "dedo en alto, un dato", "hombros": "se encoge de hombros", "caderas": "manos en la cadera",
         "presenta": "enseña algo", "niega": "dice que no con el dedo"}
GESTOS = ["chula", "feliz", "sorpresa", "seria"]
TIPOS = ["habla", "coche", "conduce", "pieza"]
ESTILO = ("Chica española de España, de unos veintidós años (castellano peninsular, con ce y zeta, nunca latino). Voz juvenil, clara y un "
          "poco aguda. Le explica algo de coches a un colega cara a cara: suelta, con picardía y ganas, riéndose un poco al final. "
          "Entonación muy viva, que sube y baja como al hablar de verdad; se sorprende, vacila y remata las frases con gracia. Ritmo "
          "tranquilo, sin correr. Nunca suena a locutora, a anuncio ni a texto leído.")

PROMPT = """Eres guionista de Kaida, una chica española de 22 años que explica coches en vídeos cortos con gráficos de consola de los 90.
Escribe UN vídeo que responda a UNA duda concreta sobre coches: cómo funciona una pieza, un mito, por qué un coche es famoso.
Que la entienda alguien que no sabe nada de coches y que quien sabe no pueda sacarle fallos.

REGLAS DEL TEXTO
- "gancho": lo que sale escrito al empezar, 3 a 6 palabras, una pregunta o una afirmación que choque ("TU ALERÓN NO CORRE MÁS").
- Entre 85 y 105 palabras en total, en 7 u 8 escenas. Ritmo tranquilo: una idea por escena.
- La primera frase es la pregunta o el golpe, sin saludos ni presentaciones. La respuesta empieza ya en la segunda escena.
- Explica el PROCESO de verdad (qué empuja a qué, por qué pasa), con palabras de la calle. Si usas un término técnico, tradúcelo.
- Castellano de España, de colega: con preguntas, exclamaciones y algún vacile. Números escritos en letra.
- Solo datos seguros y comprobables. Si no estás segura de una cifra, no la pongas. Nada de animar a correr en la calle.
- La última frase pide mandárselo a alguien, con una broma NUEVA sobre el tema de este vídeo (nada de copiar bromas de otros vídeos).
- Nada de accidentes ni muertes.

ESCENAS: usa SOLO estos valores.
- "tipo":
  "habla" = Kaida a cámara (puede llevar "coche" detrás). Para la primera, la última y como mucho otra más.
  "pieza" = Kaida enseña una pieza flotando: necesita "pieza". Úsala cuando la frase hable de ESA pieza, nunca de otra.
  "coche" = la cámara rodea un coche aparcado con Kaida al lado: necesita "coche".
  "conduce" = Kaida al volante, en marcha: necesita "coche" ({interior}) y "mundo" ({rectos}).
- "coche": {coches}
- "pieza": {piezas}
- "mundo": {mundos}
- "pose" (en habla y coche): {poses}
- "gesto": {gestos}
- "rotulo": en 2 o 3 escenas, 1 a 3 palabras en MAYÚSCULAS con la cifra, el nombre o el resultado clave de esa frase (nada de palabras sueltas sin gracia); en las demás "".
- "dato": en 2 o 3 escenas, una gráfica en vez de "rotulo" (nunca los dos a la vez); en las demás null. Formatos:
  {{"tipo": "medidor", "valor": 280, "max": 400, "unidad": "CV"}} = un reloj que sube hasta esa cifra. Solo cifras seguras que se digan en la frase.
  {{"tipo": "compara", "a": ["ANTES", "280"], "b": ["DESPUÉS", "320"]}} = dos cosas enfrentadas, 1 o 2 palabras cada una.
  {{"tipo": "lista", "puntos": ["DOS TURBOS", "SEIS CILINDROS"]}} = 2 o 3 puntos de 1 a 3 palabras que salen uno tras otro.
- Lo que se ve tiene que ser lo que se dice. Si nombras un coche de la lista, que salga ese. No nombres coches que no estén en ella.
- Que cada escena cambie de tipo, coche, pieza o mundo respecto a la anterior. Al menos una "conduce".
- "pieza" solo en estos mundos, cambiando de uno a otro: {taller}. Como mucho 3 escenas "pieza" en todo el vídeo.
- "autopista" solo sirve para "conduce".

TEMAS YA HECHOS (elige otro distinto): {hechos}

Devuelve SOLO JSON:
{{"topic": "tema en pocas palabras", "title": "título para YouTube, máximo 60 caracteres, con el dato", "gancho": "...",
"escenas": [{{"frase": "...", "tipo": "...", "coche": "", "pieza": "", "mundo": "...", "pose": "...", "gesto": "...", "rotulo": "", "dato": null}}],
"caption": "1 o 2 frases con el dato y una pregunta para comentar", "hashtags": ["#coches", "... (5 en total)"]}}"""

REVISION = """Eres mecánico e ingeniero de automoción y revisas un guion antes de publicarlo. Sé estricto con los datos y con las explicaciones
de cómo funciona cada cosa. Es divulgación para gente de la calle: acepta el lenguaje coloquial, las comparaciones y las simplificaciones
que no lleven a una idea equivocada. Si una frase está mal, no tumbes el guion: reescríbela en "correcciones".
Tema: {topic}
Texto en pantalla: {gancho}
{texto}

Devuelve SOLO JSON: {{"valido": true o false (false si la idea principal o el gancho es falso o engañoso),
"problemas": ["..."], "correcciones": [{{"escena": número, "frase": "frase corregida, mismo tono y longitud parecida"}}]}}"""


def _lista(d):
    return ", ".join(f"{k} ({v})" for k, v in d.items())


def _dato(d):
    """Solo pasan los formatos que el motor sabe dibujar."""
    if not isinstance(d, dict):
        return None
    tx = lambda v, n: str(v).strip().upper()[:n]
    try:
        if d.get("tipo") == "medidor" and float(d["valor"]) > 0:
            v = float(d["valor"])
            return {"tipo": "medidor", "valor": v, "max": max(v, float(d.get("max") or v * 1.25)), "unidad": tx(d.get("unidad") or "", 8)}
        if d.get("tipo") == "compara" and len(d["a"]) == 2 and len(d["b"]) == 2:
            return {"tipo": "compara", "a": [tx(x, 14) for x in d["a"]], "b": [tx(x, 14) for x in d["b"]]}
        if d.get("tipo") == "lista" and len(d["puntos"]) >= 2:
            return {"tipo": "lista", "puntos": [tx(x, 24) for x in d["puntos"][:3]]}
    except (KeyError, TypeError, ValueError):
        pass
    return None


def _limpia(g):
    """Deja solo valores que el motor conoce. Devuelve el motivo si el guion no sirve."""
    es = [e for e in g.get("escenas") or [] if isinstance(e, dict) and str(e.get("frase", "")).strip()]
    n = sum(len(e["frase"].split()) for e in es)
    if not 6 <= len(es) <= 9 or not 70 <= n <= 125:
        return f"{len(es)} escenas y {n} palabras"
    if not str(g.get("gancho", "")).strip() or len(g["gancho"].split()) > 8:
        return "gancho vacío o largo"
    for i, e in enumerate(es):
        e["frase"] = re.sub(r"\s+", " ", re.sub(r"[<>]", "", e["frase"])).strip()
        e["coche"] = e.get("coche") if e.get("coche") in COCHES else ""
        e["pieza"] = e.get("pieza") if e.get("pieza") in PIEZAS else ""
        e["mundo"] = e.get("mundo") if e.get("mundo") in MUNDOS else "tokio"
        e["pose"] = e.get("pose") if e.get("pose") in POSES else "cruzada"
        e["gesto"] = e.get("gesto") if e.get("gesto") in GESTOS else "chula"
        e["dato"] = _dato(e.get("dato"))
        e["rotulo"] = "" if e["dato"] else str(e.get("rotulo") or "").strip().upper()[:22]
        t = e.get("tipo") if e.get("tipo") in TIPOS else "habla"
        if t == "pieza" and not e["pieza"] or t in ("coche", "conduce") and not e["coche"]:
            t = "habla"
        if t == "conduce" and e["coche"] not in CON_INTERIOR:
            t = "coche"
        if t == "conduce" and e["mundo"] not in RECTOS:
            e["mundo"] = "autopista"
        if t == "pieza":
            antes = es[i - 1]["mundo"] if i else ""
            if e["mundo"] not in TALLER or e["mundo"] == antes:
                e["mundo"] = next(m for m in TALLER[i % 5:] + TALLER if m != antes)
        elif t == "coche" and e["mundo"] in ("puerto", "costa") or t != "conduce" and e["mundo"] == "autopista":
            e["mundo"] = "gasolinera"
        if t == "habla" and e["mundo"] in ("roma", "leon"):
            e["coche"] = ""
        e["tipo"] = t
    if sum(e["tipo"] == "pieza" for e in es) > 4:
        return "demasiadas escenas de piezas"
    if sum(e["tipo"] == "habla" for e in es) > 4:
        return "demasiadas escenas hablando a cámara"
    g["escenas"], g["gancho"] = es, g["gancho"].strip().upper()
    return ""


def _revisa(g):
    texto = "\n".join(f"[{i}] {e['frase']}" + (f" (en pantalla: {json.dumps(e['dato'], ensure_ascii=False)})" if e.get("dato") else "") for i, e in enumerate(g["escenas"]))
    r = script_gen._chat(REVISION.format(topic=g.get("topic"), gancho=g["gancho"], texto=texto))
    pr = "; ".join(p for p in r.get("problemas") or [] if isinstance(p, str))[:300]
    cor = r.get("correcciones") or []
    if r.get("valido") is not True or len(cor) > 3:
        return f"datos dudosos: {pr}"
    for c in cor:
        i, f = c.get("escena"), str(c.get("frase") or "").strip()
        if isinstance(i, int) and 0 <= i < len(g["escenas"]) and f:
            g["escenas"][i]["frase"] = f
    print(f"[revisión] correcto, {len(cor)} frases corregidas. {pr}")
    return ""


def crea(historial):
    hechos = [h["topic"] for h in historial if h.get("topic")]
    p = PROMPT.format(coches=_lista(COCHES), interior=", ".join(CON_INTERIOR), rectos=", ".join(RECTOS), taller=", ".join(TALLER), piezas=_lista(PIEZAS),
                      mundos=_lista(MUNDOS), poses=_lista(POSES), gestos=", ".join(GESTOS), hechos="; ".join(hechos[-80:]) or "ninguno")
    fallo = ""
    for n in range(7):
        g = script_gen._chat(p + (f"\n\nTu intento anterior no valió: {fallo}. Escribe otro con el mismo tema sin esos fallos, o cambia de tema." if fallo else ""), temperature=1.0)
        fallo = _limpia(g) or (f"tema repetido ({g.get('topic')})" if script_gen.is_repeat(g, historial) else "")
        fallo = fallo or _revisa(g) or _limpia(g)  # sin revisión de datos no hay vídeo
        if not fallo:
            return g
        print(f"[guion] intento {n + 1} descartado: {fallo}")
    raise RuntimeError(f"No ha salido un guion válido: {fallo}")


def creditos(g):
    """Cita obligatoria (CC BY 4.0) de los modelos de coches que salen."""
    import os
    m = os.path.join(os.path.dirname(os.path.abspath(__file__)), "motor", "creditos.json")
    c = json.load(open(m, encoding="utf-8"))
    ids = sorted({e["coche"] for e in g["escenas"] if e.get("coche")})
    if not ids:
        return ""
    return ("Modelos 3D (Sketchfab, CC BY 4.0, modificados): " if len(ids) > 1 else "Modelo 3D (Sketchfab, CC BY 4.0, modificado): ") + \
        "; ".join(f"\"{c[i]['nombre']}\" de {c[i]['autor']}" for i in ids) + "."
