import csv
import json
import os
import random
import shutil
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from Jogador import jogador_speedrun

ORDEM_CATEGORIAS = ["Grande", "Medio", "Pequeno"]


def carregar_dados_json(arquivo_json: str) -> list[dict]:
    if not os.path.exists(arquivo_json):
        return []
    try:
        with open(arquivo_json, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []


def salvar_dados_json(arquivo_json: str, dados: list[dict]):
    with open(arquivo_json, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=4, ensure_ascii=False)


def garantir_backup(arquivo_json: str):
    if not os.path.exists(arquivo_json):
        return
    base, ext = os.path.splitext(arquivo_json)
    arquivo_backup = f"{base}_backup{ext}"
    if not os.path.exists(arquivo_backup):
        shutil.copy2(arquivo_json, arquivo_backup)
        print(f"Backup de segurança criado em: {arquivo_backup}")


def carregar_pool_categorizado(arquivo_csv: str) -> dict[str, list[str]]:
    por_cat: dict[str, list[str]] = {c: [] for c in ORDEM_CATEGORIAS}
    with open(arquivo_csv, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cat = row.get("categoria", "").strip()
            url = row.get("url", "").strip()
            if cat in por_cat and url:
                por_cat[cat].append(url)
    return por_cat


def mostrar_resumo_matriz(dados: list[dict]):
    if not dados:
        print("Nenhum dado registrado ainda.")
        return

    df = pd.DataFrame(dados)
    total = len(df)
    vitorias = int(df["Encontrado"].sum())
    print("\n" + "=" * 62)
    print(f"RESUMO ATUAL: {vitorias}/{total} vitórias ({(vitorias / total) * 100:.1f}%)")
    print("=" * 62)
    print(f"{'Origem \\ Alvo':<15} | {'Grande':<14} | {'Medio':<14} | {'Pequeno':<14}")
    print("-" * 62)

    for orig in ORDEM_CATEGORIAS:
        celulas = []
        for dest in ORDEM_CATEGORIAS:
            sub = df[(df["categoria_start"] == orig) & (df["alvo_categoria"] == dest)]
            n = len(sub)
            if n == 0:
                celulas.append(f"{'0/0 (---)':<14}")
            else:
                w = int(sub["Encontrado"].sum())
                pct = (w / n) * 100
                celulas.append(f"{f'{w}/{n} ({pct:.0f}%)':<14}")
        print(f"{orig:<15} | {' | '.join(celulas)}")
    print("=" * 62 + "\n")


def completar_celulas_faltantes(
    arquivo_json: str = "dados_speedrun.json",
    arquivo_pool: str = "links_para_teste_categorizados.csv",
    meta_por_celula: int = 15,
    limite_partidas_agora: int | None = None,
    delay: float = 0.8,
):
    """
    Roda partidas apenas nas células abaixo de meta_por_celula, priorizando
    as mais vazias primeiro. Use limite_partidas_agora para testes rápidos.
    """
    garantir_backup(arquivo_json)
    por_cat = carregar_pool_categorizado(arquivo_pool)
    dados_historicos = carregar_dados_json(arquivo_json)

    print("Links disponíveis no pool:", {c: len(urls) for c, urls in por_cat.items()})
    mostrar_resumo_matriz(dados_historicos)

    pares_jogados = {(d["link_start"], d["link_alvo"]) for d in dados_historicos}

    # Calcula quantas partidas faltam em cada célula e ordena da mais vazia para a mais cheia
    plano = []
    for cat_start in ORDEM_CATEGORIAS:
        for cat_alvo in ORDEM_CATEGORIAS:
            atual = sum(
                1
                for d in dados_historicos
                if d["categoria_start"] == cat_start and d["alvo_categoria"] == cat_alvo
            )
            faltam = max(0, meta_por_celula - atual)
            if faltam > 0:
                plano.append((atual, cat_start, cat_alvo, faltam))

    plano.sort(key=lambda item: item[0])

    if not plano:
        print(f"Todas as 9 células já atingiram a meta de {meta_por_celula} partidas!")
        return

    rodadas_nesta_sessao = 0

    try:
        for _, cat_start, cat_alvo, faltam in plano:
            if not por_cat[cat_start] or not por_cat[cat_alvo]:
                print(f"Pool insuficiente para {cat_start} -> {cat_alvo}. Pulando.")
                continue

            print(f"\n>>> Preenchendo {cat_start} -> {cat_alvo} (faltam {faltam})")
            concluidas = 0
            tentativas = 0

            while concluidas < faltam and tentativas < faltam * 10:
                if limite_partidas_agora is not None and rodadas_nesta_sessao >= limite_partidas_agora:
                    print(f"\nLimite de {limite_partidas_agora} partidas desta rodada atingido.")
                    return

                tentativas += 1
                link_start = random.choice(por_cat[cat_start])
                link_alvo = random.choice(por_cat[cat_alvo])

                if link_start == link_alvo or (link_start, link_alvo) in pares_jogados:
                    continue

                print("-" * 55)
                print(f"🎮 [{cat_start} -> {cat_alvo}] {concluidas + 1}/{faltam} (Sessão: {rodadas_nesta_sessao + 1})")
                print(f"Origem : {link_start}")
                print(f"Destino: {link_alvo}")

                passos, tempo_total, encontrou_alvo = jogador_speedrun(
                    link_start, link_alvo, delay=delay
                )

                if passos is not None and tempo_total is not None and passos > 0:
                    dados_partida = {
                        "link_start": link_start,
                        "link_alvo": link_alvo,
                        "tempo_total": tempo_total,
                        "tempo_medio_links": tempo_total / passos,
                        "n_links": passos,
                        "categoria_start": cat_start,
                        "alvo_categoria": cat_alvo,
                        "Encontrado": bool(encontrou_alvo),
                    }
                    dados_historicos.append(dados_partida)
                    pares_jogados.add((link_start, link_alvo))
                    salvar_dados_json(arquivo_json, dados_historicos)

                    concluidas += 1
                    rodadas_nesta_sessao += 1
                else:
                    print("Partida ignorada (erro de acesso à página alvo).")

    except KeyboardInterrupt:
        print("\nExecução interrompida manualmente. Todo o progresso concluído já foi salvo.")
    finally:
        mostrar_resumo_matriz(dados_historicos)


def gerar_graficos(arquivo_json: str = "dados_speedrun.json", pasta_saida: str = "assets"):
    os.makedirs(pasta_saida, exist_ok=True)
    dados = carregar_dados_json(arquivo_json)
    if not dados:
        print("Sem dados para gerar gráficos.")
        return

    df = pd.DataFrame(dados)
    vitorias_df = df[df["Encontrado"] == True]
    sns.set_theme(style="darkgrid")

    # 1. HISTOGRAMA DE TEMPO TOTAL (partidas com sucesso)
    if not vitorias_df.empty:
        plt.figure(figsize=(10, 6))
        max_tempo = max(5, int(np.ceil(float(vitorias_df["tempo_total"].max()) / 5.0) * 5))
        mediana_tempo = float(vitorias_df["tempo_total"].median())

        sns.histplot(
            data=vitorias_df,
            x="tempo_total",
            binwidth=5,
            binrange=(0, max_tempo),
            kde=True,
            color="#2c7bb6",
            edgecolor="white",
            linewidth=1.2,
            alpha=0.75,
        )
        plt.axvline(
            mediana_tempo,
            color="#fdae61",
            linestyle="--",
            linewidth=2,
            label=f"Mediana: {mediana_tempo:.1f}s (n={len(vitorias_df)})",
        )
        plt.xticks(np.arange(0, max_tempo + 5, 5))
        plt.title("Distribuição do Tempo Total — Partidas com Sucesso", fontsize=14, color="white", pad=12)
        plt.xlabel("Tempo total (s)", fontsize=12, color="white")
        plt.ylabel("Quantidade de Partidas", fontsize=12, color="white")
        plt.legend(facecolor="#1a1a1a", edgecolor="white", labelcolor="white")

        plt.gcf().patch.set_facecolor("#111111")
        plt.gca().set_facecolor("#111111")
        plt.gca().tick_params(colors="white")
        plt.tight_layout()
        plt.savefig(os.path.join(pasta_saida, "grafico_tempo_total.png"), facecolor="#111111", dpi=150)
        plt.close()

    # 2. HEATMAP DE TAXA DE SUCESSO (0-100%, colorbar e n por célula)
    taxa = (
        df.pivot_table(index="categoria_start", columns="alvo_categoria", values="Encontrado", aggfunc="mean")
        .reindex(index=ORDEM_CATEGORIAS, columns=ORDEM_CATEGORIAS)
        * 100
    )
    contagem = (
        df.pivot_table(index="categoria_start", columns="alvo_categoria", values="Encontrado", aggfunc="count")
        .reindex(index=ORDEM_CATEGORIAS, columns=ORDEM_CATEGORIAS)
        .fillna(0)
        .astype(int)
    )

    contagem_arr = contagem.to_numpy(dtype=int)
    taxa_arr = taxa.to_numpy(dtype=float)

    anotacoes = []
    for i in range(len(ORDEM_CATEGORIAS)):
        linha = []
        for j in range(len(ORDEM_CATEGORIAS)):
            n = int(contagem_arr[i, j])
            val = float(taxa_arr[i, j]) if n > 0 else 0.0
            linha.append(f"{val:.1f}%\n(n={n})" if n > 0 else "Sem dados\n(n=0)")
        anotacoes.append(linha)

    plt.figure(figsize=(8.5, 7))
    ax = sns.heatmap(
        taxa,
        annot=np.array(anotacoes),
        fmt="",
        cmap="viridis",
        vmin=0,
        vmax=100,
        cbar=True,
        cbar_kws={"label": "Taxa de Sucesso (%)"},
        square=True,
        linewidths=1.5,
        linecolor="#111111",
        annot_kws={"size": 11, "weight": "bold"},
    )
    ax.figure.axes[-1].yaxis.label.set_color("white")
    ax.figure.axes[-1].tick_params(colors="white")
    taxa_geral = float(df["Encontrado"].mean()) * 100
    plt.title(
        f"Taxa de Sucesso por Tamanho de Página (Geral: {taxa_geral:.1f}% | N={len(df)})",
        fontsize=13,
        color="white",
        pad=16,
    )
    plt.ylabel("Categoria Inicial", fontsize=12, color="white")
    plt.xlabel("Categoria Alvo", fontsize=12, color="white")
    plt.gcf().patch.set_facecolor("#111111")
    plt.gca().set_facecolor("#222222")
    plt.gca().tick_params(colors="white")
    plt.tight_layout()
    plt.savefig(os.path.join(pasta_saida, "heatmap_sucesso.png"), facecolor="#111111", dpi=150)
    plt.close()

    # 3. HISTOGRAMA DO NÚMERO DE PASSOS (n_links)
    if not vitorias_df.empty:
        plt.figure(figsize=(10, 6))
        max_passos = int(vitorias_df["n_links"].max())
        mediana_passos = float(vitorias_df["n_links"].median())

        sns.histplot(
            data=vitorias_df,
            x="n_links",
            discrete=True,
            color="#41b6c4",
            edgecolor="white",
            linewidth=1.2,
            alpha=0.85,
        )
        plt.axvline(
            mediana_passos,
            color="#fdae61",
            linestyle="--",
            linewidth=2,
            label=f"Mediana: {mediana_passos:.0f} passos",
        )
        plt.xticks(range(1, max_passos + 1))
        plt.title("Distribuição do Número de Passos — Partidas com Sucesso", fontsize=14, color="white", pad=12)
        plt.xlabel("Número de Cliques (Passos)", fontsize=12, color="white")
        plt.ylabel("Quantidade de Partidas", fontsize=12, color="white")
        plt.legend(facecolor="#1a1a1a", edgecolor="white", labelcolor="white")

        plt.gcf().patch.set_facecolor("#111111")
        plt.gca().set_facecolor("#111111")
        plt.gca().tick_params(colors="white")
        plt.tight_layout()
        plt.savefig(os.path.join(pasta_saida, "grafico_passos.png"), facecolor="#111111", dpi=150)
        plt.close()

    print(f"Gráficos salvos em '{pasta_saida}/'.")


if __name__ == "__main__":
    completar_celulas_faltantes(
        meta_por_celula=17,
        limite_partidas_agora=11,
        delay=0.8,
    )
    gerar_graficos()