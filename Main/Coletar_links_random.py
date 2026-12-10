import csv
import json
import os
from Scraping import pegar_HTML, pegar_todos_links_validos, link_limpo

URL_RANDOM = "https://en.wikipedia.org/wiki/Special:Random"
URL_GOOD_ARTICLES = "https://en.wikipedia.org/wiki/Special:RandomInCategory/Good_articles"


def classificar_por_qtd(qtd_links: int) -> str:
    if qtd_links >= 800:
        return "Grande"
    if qtd_links >= 500:
        return "Medio"
    return "Pequeno"


def salvar_csv(arquivo_saida: str, pool: dict[str, dict]):
    with open(arquivo_saida, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["url", "categoria", "qtd_links"])
        for url, info in pool.items():
            writer.writerow([url, info["categoria"], info["qtd_links"]])


def contar_categorias(pool: dict[str, dict]) -> dict[str, int]:
    cont = {"Grande": 0, "Medio": 0, "Pequeno": 0}
    for info in pool.values():
        if info["categoria"] in cont:
            cont[info["categoria"]] += 1
    return cont


def coletar_links_balanceados(
    arquivo_saida: str = "links_para_teste_categorizados.csv",
    arquivo_json: str = "dados_speedrun.json",
    arquivo_seed_csv: str = "links_para_teste.csv",
    meta_medios: int = 100,
    meta_pequenos: int = 100,
    min_links_pequeno: int = 30,
    delay: float = 0.5,
):
    """
    Expande o CSV categorizado até atingir meta_medios e meta_pequenos,
    usando Special:Random para Pequeno e Good_articles para Medio.
    """
    pool: dict[str, dict] = {}

    # 1. Carrega o CSV já existente (retoma exatamente de onde parou)
    if os.path.exists(arquivo_saida):
        with open(arquivo_saida, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                pool[row["url"]] = {
                    "categoria": row["categoria"],
                    "qtd_links": row["qtd_links"],
                }

    # 2. Garante que todos os links do dados_speedrun.json estejam no pool
    if os.path.exists(arquivo_json):
        with open(arquivo_json, "r", encoding="utf-8") as f:
            dados = json.load(f)
        for item in dados:
            for col_url, col_cat in (("link_start", "categoria_start"), ("link_alvo", "alvo_categoria")):
                url = item[col_url]
                if url not in pool:
                    pool[url] = {"categoria": item[col_cat], "qtd_links": ""}

    salvar_csv(arquivo_saida, pool)
    contagem = contar_categorias(pool)
    print(f"Pool inicial carregado: {contagem}")

    def tentar_adicionar(url_origem: str, aceitar_categorias: set[str]):
        try:
            soup, url_real = pegar_HTML(url_origem, return_url=True, delay=delay)
        except Exception as e:
            print(f"Erro ao acessar {url_origem}: {e}")
            return

        if url_real in pool or not link_limpo(url_real):
            return

        qtd_links = len(pegar_todos_links_validos(soup))
        if qtd_links < min_links_pequeno:
            print(f"[Ignorado - stub] {qtd_links} links | {url_real}")
            return

        categoria = classificar_por_qtd(qtd_links)

        if categoria in aceitar_categorias:
            pool[url_real] = {"categoria": categoria, "qtd_links": qtd_links}
            contagem[categoria] += 1
            salvar_csv(arquivo_saida, pool)
            print(f"[+1 {categoria}] ({qtd_links} links) | {contagem} | {url_real}")
        else:
            print(f"[Ignorado - {categoria}] ({qtd_links} links) | {url_real}")

    # 3. Aproveita os links ainda não classificados do links_para_teste.csv
    if os.path.exists(arquivo_seed_csv):
        with open(arquivo_seed_csv, "r", encoding="utf-8") as f:
            seeds = [linha.strip().strip('"') for linha in f.readlines()[1:] if linha.strip()]

        pendentes = [u for u in seeds if u not in pool]
        if pendentes and (contagem["Medio"] < meta_medios or contagem["Pequeno"] < meta_pequenos):
            print(f"\n--- Verificando {len(pendentes)} links restantes de {arquivo_seed_csv} ---")
            for url_seed in pendentes:
                precisamos = set()
                if contagem["Medio"] < meta_medios:
                    precisamos.add("Medio")
                if contagem["Pequeno"] < meta_pequenos:
                    precisamos.add("Pequeno")
                if not precisamos:
                    break
                tentar_adicionar(url_seed, precisamos)

    # 4. Fase Pequeno: usa Special:Random (e aproveita qualquer Medio que cair)
    if contagem["Pequeno"] < meta_pequenos:
        print(f"\n--- Fase Pequeno (meta: {meta_pequenos}) via Special:Random ---")
        while contagem["Pequeno"] < meta_pequenos:
            aceitar = {"Pequeno"}
            if contagem["Medio"] < meta_medios:
                aceitar.add("Medio")
            tentar_adicionar(URL_RANDOM, aceitar)

    # 5. Fase Medio: usa Good_articles (alta concentração de artigos de 500 a 799 links)
    if contagem["Medio"] < meta_medios:
        print(f"\n--- Fase Medio (meta: {meta_medios}) via Good_articles ---")
        while contagem["Medio"] < meta_medios:
            tentar_adicionar(URL_GOOD_ARTICLES, {"Medio"})

    print(f"\nColeta finalizada! Arquivo salvo em '{arquivo_saida}'.")
    print(f"Resumo final: {contagem}")


if __name__ == "__main__":
    coletar_links_balanceados(meta_medios=100, meta_pequenos=100, min_links_pequeno=30)