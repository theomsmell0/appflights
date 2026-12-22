"""Monitor de passagens internacionais baratas saindo do Brasil (so biblioteca padrao).

python monitor.py            uma verificacao
python monitor.py --simular  mostra o que avisaria, sem enviar nem gravar
python monitor.py --teste    envia uma notificacao de teste
python monitor.py --loop 30  verifica a cada 30 minutos, sem parar
"""
import argparse, datetime as dt, html, json, os, re, sys, time, unicodedata
import urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ESTADO = AQUI / "estado.json"
FALHAS_PARA_AVISAR = 6

# Palavras procuradas nos titulos (sem acento, minusculas).
DESTINOS = {
    "America do Sul": "america do sul|argentina|buenos aires|bariloche|mendoza|ushuaia|patagonia|chile|santiago|atacama|uruguai|montevideu|punta del este|peru|lima|cusco|colombia|bogota|cartagena|medellin|san andres|equador|quito|galapagos|bolivia|la paz|paraguai|assuncao|venezuela|caracas|guiana|suriname",
    "Caribe": "caribe|punta cana|republica dominicana|aruba|curacao|jamaica|bahamas|cuba|havana|barbados|porto rico|san juan|st maarten|saint martin|martinica|trinidad",
    "America Central e Mexico": "mexico|cancun|tulum|panama|costa rica|guatemala|el salvador|belize|honduras|nicaragua",
    "America do Norte": "eua|estados unidos|orlando|miami|florida|tampa|fort lauderdale|nova york|new york|ny|big apple|boston|chicago|los angeles|california|las vegas|san francisco|washington|atlanta|dallas|houston|seattle|havai|canada|toronto|montreal|vancouver",
    "Europa": "europa|portugal|lisboa|espanha|madri|madrid|barcelona|malaga|valencia|sevilha|franca|paris|italia|roma|milao|veneza|napoles|inglaterra|londres|reino unido|escocia|irlanda|dublin|holanda|amsterda|amsterdam|belgica|bruxelas|alemanha|berlim|frankfurt|munique|suica|zurique|genebra|austria|viena|grecia|atenas|croacia|zagreb|albania|chipre|malta|polonia|varsovia|hungria|budapeste|praga|republica tcheca|romenia|bucareste|nordicos|suecia|estocolmo|noruega|oslo|dinamarca|copenhague|finlandia|helsinque|islandia",
    "Africa": "africa|africa do sul|cidade do cabo|joanesburgo|marrocos|marrakech|casablanca|egito|cairo|angola|luanda|cabo verde|etiopia|quenia|tanzania|zanzibar|mocambique|namibia|seychelles|mauricio|tunisia",
    "Oriente Medio": "oriente medio|dubai|emirados|abu dhabi|doha|catar|israel|tel aviv|jordania|turquia|istambul|libano|arabia saudita|oma",
    "Asia": "asia|japao|toquio|osaka|coreia|seul|china|pequim|xangai|guangzhou|hong kong|taiwan|tailandia|bangkok|phuket|vietna|indonesia|bali|singapura|malasia|filipinas|india|nova delhi|mumbai|maldivas|sri lanka|nepal",
    "Oceania": "oceania|australia|sydney|melbourne|nova zelandia|auckland|taiti|polinesia|fiji",
}
DESTINOS_RE = {r: re.compile(rf"\b(?:{p})\b") for r, p in DESTINOS.items()}
PAISES = {
    "America do Sul": "AR CL UY PE CO EC BO PY VE GY SR GF FK",
    "Caribe": "DO AW CW JM BS CU BB PR SX MF MQ GP TT HT LC AG KN GD VC DM KY TC VG VI AI BQ BL MS",
    "America Central e Mexico": "MX PA CR GT SV BZ HN NI",
    "America do Norte": "US CA BM GL PM",
    "Europa": "PT ES FR IT GB IE NL BE LU DE CH AT GR HR AL CY MT PL HU CZ SK SI RO BG SE NO DK FI IS EE LV LT RS BA ME MK XK MD UA BY RU GI FO MC AD GE AM AZ",
    "Oriente Medio": "AE QA IL JO TR LB SA OM BH KW IQ IR SY YE PS",
    "Asia": "JP KR KP CN HK MO TW TH VN ID SG MY PH IN MV LK NP BD BT KH LA MM MN BN TL PK AF KZ UZ KG TJ TM",
    "Oceania": "AU NZ PF FJ NC PG WS TO VU SB CK GU MP PW FM MH KI NR TV AS NU WF TK NF CX CC",
}
REGIAO_DO_PAIS = {p: r for r, ps in PAISES.items() for p in ps.split()}

VOO = re.compile(r"\b(voo|voos|voe|passagem|passagens|aereas?|trecho)\b")
NAO_E_SO_VOO = re.compile(r"\b(pacotes?|hotel|hoteis|hospedagem|hospedagens|resorts?|seguro|cruzeiros?|aluguel|ingressos?|cashback|por pessoa|compra de (?:milhas|pontos))\b")
PRECO = re.compile(r"r\$\s*(\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{2})?(?![.,]?\d)(?!\s*(?:off\b|de desconto|\+|mil\b))")
TRECHO = re.compile(r"\b(?:o|por|cada) trecho\b|\btrechos?\b|\bso ida\b|\bsomente ida\b")
IDA_E_VOLTA = re.compile(r"\bida e volta\b")

# Titulo que cita outra cidade de saida, sem citar Sao Paulo, Belem nem "mais cidades", e ignorado.
OUTRA_SAIDA = re.compile(r"\b(?:saindo|partindo|voe|voos?|passagens|trechos?|volta) (?:de|do|da) (?:rio|belo horizonte|bh|brasilia|curitiba|porto alegre|salvador|recife|fortaleza|campinas|manaus|florianopolis|natal|goiania|vitoria|maceio)\b")
SAIDA_ACEITA = re.compile(r"\b(?:sao paulo|sp|guarulhos|belem|cidades)\b")
# Voo do exterior para ca ("de Lisboa para Belem") nao interessa.
CHEGA_NO_BRASIL = re.compile(r"\bd[eoa] (?:" + "|".join(DESTINOS.values()) + r") para (?:o )?(?:brasil|sao paulo|rio|belem|salvador|recife|fortaleza|natal|maceio|brasilia|belo horizonte|porto alegre|curitiba|florianopolis|manaus)\b")
SAIDA_BELEM = re.compile(r"\bbelem\b")
NOMES_ORIGEM = {"SAO": "São Paulo", "BEL": "Belém"}


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", html.unescape(texto).lower())
    return re.sub(r"\s+", " ", "".join(c for c in texto if not unicodedata.combining(c)))


def reais(valor):
    return f"R$ {valor:,.0f}".replace(",", ".")


def analisar_titulo(titulo, tetos):
    """Devolve regiao, preco e teto se o titulo for voo internacional em reais; senao None."""
    t = normalizar(titulo)
    if not VOO.search(t) or NAO_E_SO_VOO.search(t):
        return None
    if CHEGA_NO_BRASIL.search(t):
        return None
    if OUTRA_SAIDA.search(t) and not SAIDA_ACEITA.search(t):
        return None
    regioes = [r for r, rx in DESTINOS_RE.items() if rx.search(t) and r in tetos]
    preco = PRECO.search(t)
    if not regioes or not preco:
        return None
    # Com varios destinos no titulo, vale o teto mais exigente.
    regiao = min(regioes, key=tetos.get)
    valor = int(preco.group(1).replace(".", ""))
    so_ida = bool(TRECHO.search(t)) and not IDA_E_VOLTA.search(t)
    return {"regiao": regiao, "preco": valor * (2 if so_ida else 1), "teto": tetos[regiao], "so_ida": so_ida}


def baixar(url, cabecalhos=None):
    req = urllib.request.Request(url, headers={"User-Agent": "monitor-de-passagens/1.0", **(cabecalhos or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def ler_feed(feed, cfg, agora):
    ofertas = []
    for item in ET.fromstring(baixar(feed["url"])).iter("item"):
        titulo = html.unescape(item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        try:
            data = parsedate_to_datetime(item.findtext("pubDate"))
        except (TypeError, ValueError):
            continue
        if agora - data > dt.timedelta(days=cfg["idade_maxima_dias"]):
            continue
        achado = analisar_titulo(titulo, cfg["teto_ida_e_volta"])
        if achado and achado["preco"] <= achado["teto"]:
            nota = " (estimado: 2x o valor do trecho)" if achado["so_ida"] else ""
            if SAIDA_BELEM.search(normalizar(titulo)):
                titulo = f"[Belém] {titulo}"
            ofertas.append({**achado, "chave": link, "titulo": titulo, "link": link,
                            "texto": f"{achado['regiao']}: {reais(achado['preco'])} ida e volta{nota}\nFonte: {feed['nome']}, publicado em {data:%d/%m}"})
    return ofertas


def ler_api(origem, token, cfg, locais):
    """Menores precos recentes por destino (Travelpayouts/Aviasales)."""
    q = urllib.parse.urlencode({"origin": origem, "currency": "brl", "unique": "true", "sorting": "price",
                                "one_way": "false", "limit": 1000, "page": 1})
    corpo = json.loads(baixar(f"https://api.travelpayouts.com/aviasales/v3/prices_for_dates?{q}",
                              {"X-Access-Token": token}))
    if not corpo.get("success"):
        raise RuntimeError(f"API recusou: {corpo.get('error')}")
    if str(corpo.get("currency", "brl")).lower() != "brl":
        raise RuntimeError("API nao respondeu em reais")
    ofertas = []
    for p in corpo.get("data") or []:
        cidade, pais = locais.get(p["destination"], (None, None))
        regiao = REGIAO_DO_PAIS.get(pais, "Africa")
        teto = cfg["teto_ida_e_volta"].get(regiao)
        if not pais or pais == "BR" or not p.get("return_at") or not teto or p["price"] > teto:
            continue
        ida, volta = p["departure_at"][:10], p["return_at"][:10]
        saida, chegada = p.get("origin_airport") or origem, p.get("destination_airport") or p["destination"]
        busca = f"Flights from {saida} to {chegada} on {ida} through {volta}"
        datas = " a ".join("/".join(reversed(d.split("-"))) for d in (ida, volta))
        ofertas.append({"regiao": regiao, "preco": p["price"], "teto": teto, "chave": f"destino:{origem}:{p['destination']}",
                        "titulo": f"[{NOMES_ORIGEM.get(origem, origem)}] {cidade} por {reais(p['price'])} ida e volta",
                        "link": "https://www.google.com/travel/flights?" + urllib.parse.urlencode({"q": busca, "curr": "BRL", "hl": "pt-BR"}),
                        "texto": f"{saida} > {chegada}, {datas}\nParadas na ida: {p.get('transfers', '?')}. Preço visto recentemente: toque para conferir."})
    return ofertas


def e_novidade(oferta, vistos, cfg, agora):
    antes = vistos.get(oferta["chave"])
    if not antes:
        return True
    if not oferta["chave"].startswith("destino:"):
        return False  # o mesmo post nunca avisa duas vezes
    caiu = oferta["preco"] <= antes["preco"] * (1 - cfg["repetir_se_cair_pct"] / 100)
    velho = agora - dt.datetime.fromisoformat(antes["quando"]) > dt.timedelta(days=cfg["repetir_apos_dias"])
    return caiu or velho


def notificar(cfg, topico, titulo, texto, link=None, prioridade=4):
    corpo = {"topic": topico, "title": titulo, "message": texto, "priority": prioridade, "tags": ["airplane"]}
    if link:
        corpo["click"] = link
    req = urllib.request.Request(cfg["servidor_ntfy"], data=json.dumps(corpo).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read()


def ler_json(caminho, padrao):
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else padrao


def gravar_estado(estado):
    tmp = ESTADO.with_suffix(".tmp")
    tmp.write_text(json.dumps(estado, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    tmp.replace(ESTADO)


def segredo(nome):
    return os.environ.get(nome.upper(), "").strip() or ler_json(AQUI / "segredos.json", {}).get(nome, "").strip()


def rodar(cfg, simular=False):
    agora = dt.datetime.now(dt.timezone.utc)
    topico, token = segredo("ntfy_topic"), segredo("travelpayouts_token")
    if not topico and not simular:
        sys.exit("Falta o ntfy_topic (segredos.json ou variavel NTFY_TOPIC).")
    estado = ler_json(ESTADO, {"vistos": {}, "falhas": {}})
    fontes = [(f["nome"], lambda f=f: ler_feed(f, cfg, agora)) for f in cfg["feeds"]]
    if token:
        locais = ler_json(AQUI / "locais.json", {})
        fontes += [(f"API {o}", lambda o=o: ler_api(o, token, cfg, locais)) for o in cfg["origens"]]
    else:
        print("Sem travelpayouts_token: usando so os sites de promocao.")

    melhores, avisos_de_falha = {}, []
    for nome, ler in fontes:
        try:
            achadas = ler()
            estado["falhas"].pop(nome, None)
            print(f"{nome}: {len(achadas)} oferta(s) abaixo do teto")
        except Exception as e:  # uma fonte fora do ar nao derruba as outras
            n = estado["falhas"][nome] = estado["falhas"].get(nome, 0) + 1
            print(f"{nome}: FALHOU ({n}x) {type(e).__name__}: {e}", file=sys.stderr)
            if n == FALHAS_PARA_AVISAR:
                avisos_de_falha.append(nome)
            continue
        for o in achadas:
            if o["chave"] not in melhores or o["preco"] < melhores[o["chave"]]["preco"]:
                melhores[o["chave"]] = o

    novas = sorted((o for o in melhores.values() if e_novidade(o, estado["vistos"], cfg, agora)),
                   key=lambda o: o["preco"] / o["teto"])
    erros_envio = 0
    for o in novas[:cfg["max_avisos_por_rodada"]]:  # o resto fica para a proxima rodada
        print(f"  -> {o['titulo']} | {o['regiao']} {reais(o['preco'])} (teto {reais(o['teto'])})")
        if simular:
            continue
        try:
            notificar(cfg, topico, o["titulo"], o["texto"], o["link"], 5 if o["preco"] <= 0.8 * o["teto"] else 4)
            estado["vistos"][o["chave"]] = {"preco": o["preco"], "quando": agora.isoformat(timespec="seconds")}
        except Exception as e:  # nao marca como visto: tenta de novo na proxima
            erros_envio += 1
            print(f"  envio falhou: {type(e).__name__}: {e}", file=sys.stderr)
    if simular:
        return 0
    if avisos_de_falha:
        try:
            notificar(cfg, topico, "Monitor de passagens com problema",
                      "Fontes sem responder: " + ", ".join(avisos_de_falha), prioridade=3)
        except Exception as e:
            erros_envio += 1
            print(f"  aviso de falha nao enviado: {e}", file=sys.stderr)
    limite = agora - dt.timedelta(days=90)
    estado["vistos"] = {k: v for k, v in estado["vistos"].items() if dt.datetime.fromisoformat(v["quando"]) > limite}
    gravar_estado(estado)
    return 1 if erros_envio else 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Monitor de passagens internacionais baratas")
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--teste", action="store_true")
    ap.add_argument("--loop", type=int, metavar="MINUTOS")
    a = ap.parse_args()
    cfg = json.loads((AQUI / "config.json").read_text(encoding="utf-8"))
    if a.teste:
        notificar(cfg, segredo("ntfy_topic"), "Monitor de passagens funcionando",
                  "É assim que as promoções vão chegar.", "https://www.google.com/travel/flights")
        print("Teste enviado.")
        return 0
    while True:
        codigo = rodar(cfg, a.simular)
        if not a.loop:
            return codigo
        time.sleep(max(a.loop, 10) * 60)


if __name__ == "__main__":
    sys.exit(main())
