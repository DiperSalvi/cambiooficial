"""Fábrica de páginas del tipo de cambio SUNAT.

Cada día (GitHub Actions, 7:47 a. m. hora de Lima):
1. Lee el tipo de cambio SBS de la API pública del BCRP (series PD04639PD compra y PD04640PD venta).
2. Calcula el tipo de cambio SUNAT de cada día: SUNAT publica el cierre SBS del día anterior,
   y si un día no hay publicación vale el anterior. (Comprobado contra SUNAT: 355 de 355 días de 2026 iguales.)
3. Fabrica la portada, una página por mes y una página por día, el sitemap y datos.json.
"""
import json, os, sys, html, shutil, datetime as dt, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "_site")
BASE = os.environ.get("SITE_URL", "").rstrip("/")
DESDE = dt.date(2026, 1, 1)
E = html.escape
MES = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"]
DIA = ["lunes","martes","miércoles","jueves","viernes","sábado","domingo"]
MAPI = {"Ene":1,"Feb":2,"Mar":3,"Abr":4,"May":5,"Jun":6,"Jul":7,"Ago":8,"Set":9,"Sep":9,"Oct":10,"Nov":11,"Dic":12}

def hoy_lima():
    return (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=5)).date()

def leer_bcrp(desde, hasta):
    if os.environ.get("BCRP_CACHE"):
        j = json.load(open(os.environ["BCRP_CACHE"]))
    else:
        url = f"https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PD04639PD-PD04640PD/json/{desde:%Y-%m-%d}/{hasta:%Y-%m-%d}"
        req = urllib.request.Request(url, headers={"User-Agent": "cambiooficial-fabrica/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            j = json.loads(r.read().decode("utf-8"))
    out = {}
    for p in j["periods"]:
        d, m, y = p["name"].split(".")
        c, v = p["values"]
        if c in ("n.d.", "") or v in ("n.d.", ""):
            continue
        out[dt.date(2000 + int(y), MAPI[m], int(d))] = (round(float(c), 3), round(float(v), 3))
    if not out:
        raise SystemExit("La API del BCRP no devolvió datos: no se publica nada.")
    return out

def serie_sunat(bcrp, hasta):
    fechas = sorted(bcrp); tc = {}; i = -1; d = DESDE
    while d <= hasta:
        while i + 1 < len(fechas) and fechas[i + 1] < d:
            i += 1
        if i >= 0:
            tc[d.isoformat()] = list(bcrp[fechas[i]])
        d += dt.timedelta(1)
    return tc

def F(k): d = dt.date.fromisoformat(k); return f"{DIA[d.weekday()]} {d.day} de {MES[d.month-1]} de {d.year}"
def r3(v): return f"{v:.3f}"
def slug_dia(k): d = dt.date.fromisoformat(k); return f"tipo-de-cambio-sunat-{d.day}-{MES[d.month-1]}-{d.year}.html"
def slug_mes(p): return f"tipo-de-cambio-sunat-{MES[int(p[5:])-1]}-{p[:4]}.html"

def head(title, desc, slug, fecha=""):
    canon = f'<link rel="canonical" href="{BASE}/{slug}">' if BASE else ""
    return f'''<!DOCTYPE html><html lang="es-PE"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">{canon}
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@300;600;800&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css"></head><body{f' data-fecha="{fecha}"' if fecha else ""}>
<header class="top"><div class="w"><a class="logo" href="./">cambio<b>oficial</b>.pe</a><div class="live" id="live"><i></i><span></span></div></div></header>'''

FOOT = '<footer><div class="w">Tipo de cambio oficial que publica SUNAT (cierre SBS del día anterior, dato tomado de la API pública del BCRP). Si una fecha no tiene publicación, vale la del día anterior. Página independiente: no es la SUNAT.</div></footer>'
SCR = '<script src="datos.js"></script><script src="app.js"></script></body></html>'

CONV = '''<div class="conv"><div class="in"><b id="cv-u">US$</b><input id="cv-a" value="100" inputmode="decimal" aria-label="Monto a convertir"></div>
<div class="mid"><div class="seg" id="cv-t" data-v="v"><button type="button" class="on" data-v="v">Venta</button><button type="button" data-v="c">Compra</button></div><button class="sw" id="cv-sw" type="button" aria-label="Invertir monedas">⇅</button></div>
<div class="res"><div class="row"><b id="cv-u2">S/</b><span class="num" id="cv-o">—</span></div><small id="cv-s"></small></div>
<div class="date"><label for="cv-d">Fecha</label><input id="cv-d" type="date"></div></div>'''

def fabricar(tc, actualizado):
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    keys = sorted(tc); last = keys[-1]; months = sorted({k[:7] for k in keys}); pages = []
    mlinks = "".join(f'<a href="{slug_mes(p)}">{MES[int(p[5:])-1]} {p[:4]}</a>' for p in reversed(months))
    def w(name, s): open(os.path.join(OUT, name), "w", encoding="utf-8").write(s); pages.append(name)

    # Portada
    t = tc[last]
    h = head("Tipo de cambio SUNAT hoy: compra y venta oficial en vivo", f"Tipo de cambio SUNAT hoy, {F(last)}: compra {r3(t[0])}, venta {r3(t[1])}. Conversor por fecha y facturas en dólares a soles.", "")
    h += f'''<section class="hero"><div class="w"><h1>Tipo de cambio SUNAT · <span id="h-date">{E(F(last))}</span></h1>
<div class="hg"><div class="rates"><div class="rate"><span>Compra</span><b class="num" id="h-c">{r3(t[0])}</b><i id="h-cc"></i></div><div class="rate"><span>Venta</span><b class="num" id="h-v">{r3(t[1])}</b><i id="h-vc"></i></div>
<div class="spark"><svg data-chart="last30" data-small role="img" aria-label="Tipo de cambio venta, últimos 30 días"></svg></div></div>{CONV}</div></div></section>
<main class="w"><section class="blk" id="facturas"><h2>Facturas en dólares a soles</h2><div class="card fx">
<div><textarea id="fx-in" aria-label="Facturas: fecha y monto en dólares, una por línea" spellcheck="false">05/03/2026 1250.00
18/03/2026 980.50
02/04/2026 3400</textarea><p class="qs">Una por línea: fecha y monto en US$. Puedes pegar dos columnas de Excel. Se usa la venta de cada fecha. (Datos de ejemplo.)</p></div>
<div><div class="tot"><div><small id="fx-n"></small><div class="num" id="fx-tot">—</div></div><button class="pri" id="fx-copy" type="button">Copiar a Excel</button></div>
<div class="tb"><table><thead><tr><th>Fecha</th><th class="n">US$</th><th class="n">Venta</th><th class="n">Soles</th></tr></thead><tbody id="fx-b"></tbody></table></div></div></div></section>
<section class="blk" id="grafico"><h2>Evolución <span class="seg"><button type="button" class="on" data-range="30">30 días</button><button type="button" data-range="90">90 días</button><button type="button" data-range="400">Año</button></span></h2>
<div class="card ch"><div class="lg"><span><i style="background:var(--acc)"></i>Venta</span><span><i style="background:var(--dusk)"></i>Compra</span></div><svg data-chart="range" role="img" aria-label="Gráfico del tipo de cambio SUNAT"></svg></div></section>
<section class="blk" id="tabla"><h2>Día por día <select id="q-m" aria-label="Mes" style="width:auto"></select></h2>
<div class="card scroll"><table><thead><tr><th>Fecha</th><th class="n">Compra</th><th class="n">Venta</th><th class="n">vs. día anterior</th></tr></thead><tbody id="q-b"></tbody></table><p class="qs" id="q-s"></p></div>
<div class="months">{mlinks}</div></section></main>'''
    w("index.html", h + FOOT + SCR)

    # Una página por mes
    for p in months:
        ks = [k for k in keys if k.startswith(p)]; m = MES[int(p[5:])-1]; y = p[:4]
        v = [tc[k][1] for k in ks]; c = [tc[k][0] for k in ks]
        imx = max(ks, key=lambda k: tc[k][1]); imn = min(ks, key=lambda k: tc[k][0])
        rows = "".join(f'<tr><td><a href="{slug_dia(k)}">{E(F(k))}</a></td><td class="n">{r3(tc[k][0])}</td><td class="n">{r3(tc[k][1])}</td></tr>' for k in reversed(ks))
        h = head(f"Tipo de cambio SUNAT {m} {y}: tabla diaria, promedio, máximo y mínimo", f"Tipo de cambio SUNAT {m} {y}: venta promedio {r3(sum(v)/len(v))}, máximo {r3(max(v))}, mínimo {r3(min(c))}.", slug_mes(p))
        h += f'''<main class="w pg"><h1>Tipo de cambio SUNAT {m} {y}</h1><p class="sub"><a href="./">Ver el de hoy y convertir →</a></p>
<div class="stats"><div><span>Venta promedio</span><b>{r3(sum(v)/len(v))}</b></div><div><span>Compra promedio</span><b>{r3(sum(c)/len(c))}</b></div><div><span>Venta máxima · {dt.date.fromisoformat(imx).day} {m[:3]}</span><b>{r3(tc[imx][1])}</b></div><div><span>Compra mínima · {dt.date.fromisoformat(imn).day} {m[:3]}</span><b>{r3(tc[imn][0])}</b></div></div>
<div class="card ch"><div class="lg"><span><i style="background:var(--acc)"></i>Venta</span><span><i style="background:var(--dusk)"></i>Compra</span></div><svg data-chart="{p}" role="img" aria-label="Gráfico de {m} {y}"></svg></div>
<section class="blk"><div class="card scroll"><table><thead><tr><th>Fecha</th><th class="n">Compra</th><th class="n">Venta</th></tr></thead><tbody>{rows}</tbody></table></div><div class="months">{mlinks}</div></section></main>'''
        w(slug_mes(p), h + FOOT + SCR)

    # Una página por día (la fábrica en serie)
    for i, k in enumerate(keys):
        d = dt.date.fromisoformat(k); c, v = tc[k]; pv = tc.get((d - dt.timedelta(1)).isoformat())
        def ch(a, b):
            if b is None: return ""
            x = round(a - b, 3)
            return f'<i class="u">▲ {r3(x)} vs. día anterior</i>' if x > 0 else f'<i class="d">▼ {r3(-x)} vs. día anterior</i>' if x < 0 else '<i class="e">igual que el día anterior</i>'
        nav = (f'<a href="{slug_dia(keys[i-1])}">← {E(F(keys[i-1]))}</a>' if i else "") + (f' · <a href="{slug_dia(keys[i+1])}">{E(F(keys[i+1]))} →</a>' if i < len(keys)-1 else "")
        h = head(f"Tipo de cambio SUNAT del {d.day} de {MES[d.month-1]} de {d.year}: compra {r3(c)}, venta {r3(v)}", f"Tipo de cambio oficial SUNAT del {F(k)}: compra {r3(c)} y venta {r3(v)}. Convierte dólares y soles con el de esa fecha.", slug_dia(k), k)
        h += f'''<section class="hero"><div class="w"><h1>Tipo de cambio SUNAT del {E(F(k))}</h1>
<div class="hg"><div class="rates"><div class="rate"><span>Compra</span><b class="num">{r3(c)}</b>{ch(c, pv[0] if pv else None)}</div><div class="rate"><span>Venta</span><b class="num">{r3(v)}</b>{ch(v, pv[1] if pv else None)}</div>
<div class="spark" style="padding:16px 20px;color:#cdbcd5;font-size:15px">{nav}<br><a href="{slug_mes(k[:7])}">Todo {MES[d.month-1]} {d.year}</a> · <a href="./">El de hoy</a></div></div>{CONV}</div></div></section>'''
        w(slug_dia(k), h + FOOT + SCR)

    for f in ("style.css", "app.js"): shutil.copy(os.path.join(HERE, "plantilla", f), OUT)
    meta = {"actualizado": actualizado, "ultimo": last}
    open(os.path.join(OUT, "datos.js"), "w").write("window.TC=" + json.dumps(tc, separators=(",", ":")) + ";window.TC_ACT=" + json.dumps(last) + ";window.TC_META=" + json.dumps(meta) + ";")
    open(os.path.join(OUT, "datos.json"), "w").write(json.dumps({"tc": tc, **meta}, separators=(",", ":")))
    if BASE:
        open(os.path.join(OUT, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{BASE}/{'' if p == 'index.html' else p}</loc></url>\n" for p in pages) + "</urlset>\n")
        open(os.path.join(OUT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    open(os.path.join(OUT, ".nojekyll"), "w").write("")
    # archivos de verificación (Google Search Console, etc.)
    import glob
    for f in glob.glob("google*.html"):
        shutil.copy(f, OUT)
    return len(pages), last

if __name__ == "__main__":
    hasta = hoy_lima()
    bcrp = leer_bcrp(DESDE - dt.timedelta(days=20), hasta)
    tc = serie_sunat(bcrp, hasta)
    n, last = fabricar(tc, dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).replace(microsecond=0).isoformat() + "Z")
    print(f"Fabricadas {n} páginas. Último tipo de cambio SUNAT: {last} -> compra {tc[last][0]}, venta {tc[last][1]}")
