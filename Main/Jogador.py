import time
import numpy as np

from Scraping import pegar_HTML, pegar_todos_links_validos
from Empeddings import SBERT_Encoder

_TRADUTOR_CACHE = None


def _obter_tradutor(tradutor=None):
    global _TRADUTOR_CACHE
    if tradutor is not None:
        return tradutor
    if _TRADUTOR_CACHE is None:
        _TRADUTOR_CACHE = SBERT_Encoder()
    return _TRADUTOR_CACHE


def _normalizar_url(href: str) -> str:
    href = href.split("#", 1)[0]
    if href.startswith("//"):
        return "https:" + href
    if href.startswith("/wiki/"):
        return "https://en.wikipedia.org" + href
    return href


def _extrair_contexto_alvo(conteudo_alvo) -> str:
    titulo_h1 = conteudo_alvo.find(id="firstHeading")
    nome_alvo = titulo_h1.get_text(strip=True) if titulo_h1 else "Unknown Target"

    primeiro_paragrafo = ""
    main_content = conteudo_alvo.find("div", id="mw-content-text") or conteudo_alvo.find(id="bodyContent")

    if main_content:
        for p in main_content.find_all("p"):
            texto_p = p.get_text(strip=True)
            if len(texto_p) > 20:
                primeiro_paragrafo = texto_p
                break

    return f"{nome_alvo}. {primeiro_paragrafo}"


def jogador_speedrun(url_atual, url_alvo, limite_passos=30, tradutor=None, delay: float = 1.0):
    tradutor = _obter_tradutor(tradutor)

    try:
        conteudo_alvo, url_alvo_real = pegar_HTML(url_alvo, return_url=True, delay=delay)
    except Exception as e:
        print(f"Erro ao acessar a página alvo: {e}")
        return None, None, False

    alvos_validos = {
        _normalizar_url(url_alvo).lower(),
        _normalizar_url(url_alvo_real).lower(),
    }

    texto_alvo_completo = _extrair_contexto_alvo(conteudo_alvo)
    print("-" * 50)
    print(f"O alvo é:\n'{texto_alvo_completo[:200]}...'")
    print("-" * 50)

    alvo_emb = tradutor.encode(texto_alvo_completo)

    visitados = set()
    passos = 0

    print("\n🚀 Iniciando o Speedrun!")
    print("-" * 50)

    tempo_inicio = time.perf_counter()

    while passos < limite_passos:
        passos += 1
        print(f"\n[{passos}] | Lendo página: {url_atual}")

        try:
            conteudo_html, url_real = pegar_HTML(url_atual, return_url=True, delay=delay)
        except Exception as e:
            tempo_total = time.perf_counter() - tempo_inicio
            print(f"Erro ao acessar a página: {e}")
            return passos, tempo_total, False

        url_atual_norm = _normalizar_url(url_atual).lower()
        url_real_norm = _normalizar_url(url_real).lower()
        visitados.add(url_atual_norm)
        visitados.add(url_real_norm)

        # Caso um redirecionamento já tenha levado direto ao alvo
        if url_real_norm in alvos_validos:
            tempo_total = time.perf_counter() - tempo_inicio
            print("-" * 50)
            print(f"🎉 VITÓRIA! Alvo alcançado em {passos} passos ({tempo_total:.2f}s).")
            return passos, tempo_total, True

        links_extraidos = pegar_todos_links_validos(conteudo_html)
        urls_para_clicar = []
        textos_para_analise = []
        visto_na_pagina = set()

        for item in links_extraidos:
            url_completa = _normalizar_url(item["href"])
            url_norm = url_completa.lower()

            # Checagem imediata de vitória antes de processar o resto da página ou rodar SBERT
            if url_norm in alvos_validos:
                tempo_total = time.perf_counter() - tempo_inicio
                tempo_medio = tempo_total / passos
                print("-" * 50)
                print(f"🎉 VITÓRIA! Encontramos o link alvo em {passos} passos!")
                print(f"⏱️ Tempo total: {tempo_total:.2f} segundos")
                print(f"📊 Tempo médio por página: {tempo_medio:.2f} segundos")
                print(f"🔗 Link final alcançado: {url_alvo_real}")
                return passos, tempo_total, True

            if url_norm not in visitados and url_norm not in visto_na_pagina:
                visto_na_pagina.add(url_norm)
                urls_para_clicar.append(url_completa)
                textos_para_analise.append(item.get("contexto", item["texto"]))

        if not urls_para_clicar:
            tempo_total = time.perf_counter() - tempo_inicio
            print("Beco sem saída! Não há links novos para explorar.")
            return passos, tempo_total, False

        links_emb = tradutor.encode(textos_para_analise)
        distancias = tradutor.calcular_distancia(alvo_emb, links_emb)
        melhor_indice = int(np.argmin(distancias))
        url_atual = urls_para_clicar[melhor_indice]

    tempo_total = time.perf_counter() - tempo_inicio
    print(f"Limite de {limite_passos} passos atingido! O bot se perdeu.")
    return passos, tempo_total, False


if __name__ == "__main__":
    INICIO = "https://en.wikipedia.org/wiki/Potato"
    ALVO = "https://en.wikipedia.org/wiki/Barack_Obama"

    jogador_speedrun(INICIO, ALVO)