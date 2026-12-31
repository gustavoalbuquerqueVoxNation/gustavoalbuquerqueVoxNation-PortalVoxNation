import json, os, re, html, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

# Cole o endereço do feed quando o jogo tiver página no itch.io
FEEDS = {
    "Vox Nation: Brasil": "https://albuquerque-voxgames.itch.io/vox-brasil/devlog.rss",
    "DECRETO": "",
    "Vox Nation: USA": "",
}

saida = {}
for jogo, url in FEEDS.items():
    saida[jogo] = []
    if not url:
        continue
    req = urllib.request.Request(url, headers={"User-Agent": "site-voxgames"})
    xml = urllib.request.urlopen(req, timeout=30).read()
    for i in ET.fromstring(xml).iter("item"):
        data = parsedate_to_datetime(i.findtext("pubDate")).strftime("%d/%m/%Y")
        saida[jogo].append({"titulo": i.findtext("title"), "link": i.findtext("link"), "data": data})

with open("devlogs.js", "w", encoding="utf-8") as f:
    f.write("window.DEVLOGS=" + json.dumps(saida, ensure_ascii=False) + ";")


# Capa e capturas de tela da página do itch.io. Se falhar, o site usa mapa.jpg.
PAGINA = "https://albuquerque-voxgames.itch.io/vox-brasil"

def baixar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "site-voxgames"})
    return urllib.request.urlopen(req, timeout=30).read()

def salvar(url, nome):
    ext = os.path.splitext(url.split("?")[0])[1] or ".png"
    dados = baixar(url)
    with open("capas/" + nome + ext, "wb") as f:
        f.write(dados)
    return "capas/" + nome + ext

capas = {"capa": "", "telas": []}
try:
    pagina = baixar(PAGINA).decode("utf-8")
    os.makedirs("capas", exist_ok=True)
    og = re.search(r'<meta[^>]*property="og:image"[^>]*>', pagina)
    if og:
        capas["capa"] = salvar(html.unescape(re.search(r'content="([^"]+)"', og.group()).group(1)), "capa")
    telas = re.findall(r'<a[^>]*href="(https://img\.itch\.zone/[^"]+)"', pagina)
    for n, url in enumerate(list(dict.fromkeys(telas))[:6], 1):
        capas["telas"].append(salvar(html.unescape(url), f"tela{n}"))
except Exception as erro:
    print("Não foi possível buscar as imagens:", erro)

with open("capas.js", "w", encoding="utf-8") as f:
    f.write("window.CAPAS=" + json.dumps(capas) + ";")


# Vídeos do canal Vox Nation: lê o endereço em videos.js e busca os mais recentes.
try:
    with open("videos.js", encoding="utf-8") as f:
        canal = re.search(r'canalVox\s*:\s*"([^"]*)"', f.read()).group(1)
    if canal:
        pagina = baixar(canal).decode("utf-8")
        cid = re.search(r'(?:"externalId":"|youtube\.com/channel/|channel_id=)(UC[\w-]{22})', pagina).group(1)
        ns = "{http://www.w3.org/2005/Atom}"
        feed = ET.fromstring(baixar("https://www.youtube.com/feeds/videos.xml?channel_id=" + cid))
        videos = [{"titulo": e.findtext(ns + "title"), "link": e.find(ns + "link").get("href")} for e in feed.findall(ns + "entry")]
        with open("canal.js", "w", encoding="utf-8") as f:
            f.write("window.CANAL=" + json.dumps(videos, ensure_ascii=False) + ";")
except Exception as erro:
    print("Não foi possível buscar os vídeos do canal:", erro)
