import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import random
import json
import os
import numpy as np

from Scraping import pegar_HTML, pegar_todos_links_validos
from Jogador import jogador_speedrun

def classificar_categoria(url):
    """
    Acessa a URL e conta quantos links válidos ela possui.
    Classifica como 'Grande', 'Medio' ou 'Pequeno'.
    """
 
    conteudo = pegar_HTML(url, delay=1)
    links = pegar_todos_links_validos(conteudo)
    qtd_links = len(links)

    if qtd_links >= 800:
        return "Grande"
    elif qtd_links >= 500:
        return "Medio"
    else:
        return "Pequeno"

def executar_testes_em_lote(arquivo_csv="links_para_teste.csv", numero_de_partidas=50):
    """
    Lê os links coletados, embaralha, cria pares e executa o bot.
    Salva os resultados em formato JSON.
    """
    nome_arquivo_saida = "dados_speedrun.json"

    with open(arquivo_csv, "r", encoding="utf-8") as f:
        lista_links = [linha.strip().strip('"') for linha in f.readlines()[1:] if linha.strip()]
    
    random.shuffle(lista_links)

    for i in range(numero_de_partidas):
        link_start = lista_links[i * 2]
        link_alvo = lista_links[(i * 2) + 1]

        print("-" * 50)
        print(f"\n🎮 Partida {i+1}/{numero_de_partidas}")
        print(f"Origem: {link_start}")
        print(f"Destino: {link_alvo}")
        
        # Definindo as categorias baseadas no volume de links
        start_cat = classificar_categoria(link_start)
        alvo_cat = classificar_categoria(link_alvo)
        
        # Executando o jogador.py
        passos, tempo_total, encontrou_alvo = jogador_speedrun(link_start, link_alvo)
        
        # Tratamento de dados 
        if passos is not None and tempo_total is not None:
            tempo_medio = tempo_total / passos
            
            dados_partida = {
                "link_start": link_start,
                "link_alvo": link_alvo,
                "tempo_total": tempo_total,
                "tempo_medio_links": tempo_medio,
                "n_links": passos,
                "categoria_start": start_cat,
                "alvo_categoria": alvo_cat,
                "Encontrado": encontrou_alvo
            }
            
            # Salvamento dos dados
            dados_historicos = []
            
            # Verifica o que já existe no JSON para não apagar o passado
            if os.path.exists(nome_arquivo_saida):
                try:
                    with open(nome_arquivo_saida, "r", encoding="utf-8") as f:
                        dados_historicos = json.load(f)
                except json.JSONDecodeError:
                    dados_historicos = []

            # Adiciona apenas a partida atual à lista
            dados_historicos.append(dados_partida)
            
            # Salva imediatamente no disco
            with open(nome_arquivo_saida, "w", encoding="utf-8") as f:
                json.dump(dados_historicos, f, indent=4)
        else:
            print("Bot não conseguiu finalizar esta partida (Beco sem saída).")
        
    print("=" * 60)

def gerar_graficos(arquivo_json="dados_speedrun.json"):
    """
    Lê o JSON com os resultados das partidas e gera os gráficos 
    de distribuição de tempo e o heatmap de taxa de sucesso.
    """
    
    # Carregando os dados do JSON
    try:
        df = pd.read_json(arquivo_json)
    except Exception as e:
        print(f"Erro ao ler o arquivo JSON: {e}")
        return

    sns.set_theme(style="darkgrid")

    # GRÁFICO 1: Distribuição do Tempo Total (Histograma)
    print("Gerando o histograma de tempos...")
    
    plt.figure(figsize=(10, 6))
    
    vitorias_df = df[df['Encontrado'] == True] 
    
    # Cria o histograma com a linha de tendência
    sns.histplot(
        data=vitorias_df, 
        x='tempo_total', 
        binwidth=5,          
        kde=True,            
        color='#2c7bb6', 
        edgecolor='white',   
        linewidth=1.5,       
        alpha=0.7           
    )
    max_tempo = int(vitorias_df['tempo_total'].max()) + 5
    plt.xticks(np.arange(0, max_tempo, 5))
    
    plt.title('Distribuição do Tempo Total — jogador_speedrun (partidas com sucesso)', fontsize=14, color='white')
    plt.xlabel('Tempo total (s)', fontsize=12)
    plt.ylabel('Quantidade de Partidas', fontsize=12)

    plt.gcf().patch.set_facecolor('#111111')
    plt.gca().set_facecolor('#111111')
    plt.gca().tick_params(colors='white')
    plt.gca().xaxis.label.set_color('white')
    plt.gca().yaxis.label.set_color('white')
    
    plt.tight_layout()
    plt.savefig('grafico_tempo_total.png', facecolor='#111111')
    plt.close()

    # GRÁFICO 2: Heatmap de Sucesso por Categoria (% Encontrada)

    print("Gerando o heatmap de eficiência...")
    
    sucesso_agrupado = df.groupby(['categoria_start', 'alvo_categoria'])['Encontrado'].mean().reset_index()
    sucesso_agrupado['Encontrado'] = sucesso_agrupado['Encontrado'] * 100
    
    matriz_sucesso = sucesso_agrupado.pivot(index='categoria_start', columns='alvo_categoria', values='Encontrado')
    ordem_categorias = ['Grande', 'Medio', 'Pequeno']
    
    # Reindexando (Ignora caso alguma categoria não tenha aparecido nos testes ainda)
    matriz_sucesso = matriz_sucesso.reindex(index=ordem_categorias, columns=ordem_categorias)
    
    plt.figure(figsize=(8, 8))
    
    # Desenhando o mapa de calor
    sns.heatmap(
        matriz_sucesso, 
        annot=True,         
        fmt=".1f",           
        cmap="viridis_r",   
        cbar=False,          
        square=True,         
        annot_kws={"size": 12}
    )
    
    plt.title('jogador_speedrun\nTaxa de Sucesso (%)', fontsize=14, color='white', pad=20)
    plt.ylabel('Categoria Inicial', fontsize=12, color='white')
    plt.xlabel('Categoria Alvo', fontsize=12, color='white')
    
    plt.gcf().patch.set_facecolor('black')
    plt.gca().tick_params(colors='white')
    
    plt.tight_layout()
    plt.savefig('heatmap_sucesso.png', facecolor='black')
    plt.close()
    
# --- ÁREA DE TESTE---    
if __name__ == "__main__":
    #executar_testes_em_lote(numero_de_partidas=100)
    gerar_graficos()

