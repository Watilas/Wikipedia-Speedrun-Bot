import time
from typing import Literal, overload
import requests
from bs4 import BeautifulSoup

try:
    import lxml  # noqa: F401
    HTML_PARSER = "lxml"
except ImportError:
    HTML_PARSER = "html.parser"

HEADERS = {
    "User-Agent": "WikipediaSpeedrunBot/1.0 (Academic/Portfolio Project; Python requests)"
}

PALAVRAS_RUINS = (
    "File:",
    "Template:",
    "Category:",
    "Help:",
    "Wikipedia:",
    "Special:",
    "(disambiguation)",
    "redlink=1",
)

# Reutiliza conexões TCP/TLS entre requisições (Keep-Alive)
_SESSION = requests.Session()
_SESSION.headers.update(HEADERS)


@overload
def pegar_HTML(url: str, return_url: Literal[False] = False, delay: float = 1) -> BeautifulSoup: ...


@overload
def pegar_HTML(url: str, return_url: Literal[True], delay: float = 1) -> tuple[BeautifulSoup, str]: ...


def pegar_HTML(url: str, return_url: bool = False, delay: float = 1):
    if delay > 0:
        time.sleep(delay)

    try:
        response = _SESSION.get(url, timeout=15)
        response.raise_for_status()
    except Exception as e:
        print(f"\nErro ao acessar a página: {e}")
        raise e

    conteudo = BeautifulSoup(response.text, HTML_PARSER)

    if return_url:
        tag_canonica = conteudo.find("link", {"rel": "canonical"})
        href = tag_canonica.get("href") if tag_canonica else None
        url_real = str(href) if href else response.url
        return conteudo, url_real

    return conteudo


def link_limpo(link: str) -> bool:
    return not any(palavra in link for palavra in PALAVRAS_RUINS)


def pegar_todos_links_validos(conteudo_txt: BeautifulSoup, contexto: int = 300):
    main = conteudo_txt.find(id="bodyContent") or conteudo_txt

    links = []
    visto = set()
    parent_frases_cache: dict[int, list[str]] = {}

    for a in main.find_all("a", href=True):
        href_raw = a.get("href")
        if not isinstance(href_raw, str):
            continue

        href = href_raw.split("#", 1)[0]
        if not href:
            continue

        if not (
            href.startswith("/wiki/")
            or href.startswith("//en.wikipedia.org/wiki/")
            or href.startswith("https://en.wikipedia.org/wiki/")
        ):
            continue

        if href in visto or not link_limpo(href):
            continue

        texto_link = a.get_text(strip=True)
        if not texto_link:
            continue

        visto.add(href)
        item = {"href": href, "texto": texto_link}

        parent = a.parent
        if parent is not None:
            pid = id(parent)
            frases = parent_frases_cache.get(pid)
            if frases is None:
                frases = parent.get_text(strip=False).split(".")
                parent_frases_cache[pid] = frases

            for frase in frases:
                if texto_link in frase:
                    texto_limpo = " ".join(frase.split())
                    if len(texto_limpo) > contexto:
                        pos = texto_limpo.find(texto_link)
                        if pos == -1:
                            texto_limpo = texto_limpo[:contexto]
                        else:
                            inicio = max(0, pos - contexto // 2)
                            texto_limpo = texto_limpo[inicio : inicio + contexto]
                    item["contexto"] = texto_limpo
                    break

        links.append(item)

    return links