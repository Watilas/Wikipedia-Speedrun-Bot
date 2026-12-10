# Wikipedia Speedrun Bot

Um agente de navegação autônoma projetado para encontrar o caminho mais curto entre dois artigos da Wikipedia em inglês utilizando **Processamento de Linguagem Natural (NLP)** e **embeddings semânticos**.

## Sobre o Projeto
O objetivo deste bot é automatizar o desafio *Wikipedia Speedrun*, no qual o agente parte de um artigo inicial e deve alcançar um artigo de destino clicando apenas nos hiperlinks internos das páginas no menor número de passos possível.

Em vez de buscas por palavras-chave exatas, o agente representa o contexto semântico do destino e dos links candidatos como vetores densos, escolhendo a cada passo a rota com maior proximidade de significado.

## Estrutura do Projeto
- `Main/Scraping.py`: Motor de extração de HTML e links válidos com reutilização de sessão HTTP, parser `lxml` e travessia direta de DOM.
- `Main/Empeddings.py`: Wrapper do modelo SBERT responsável pela vetorização dos textos e cálculo de distância de cosseno.
- `Main/Jogador.py`: Lógica principal do agente de navegação (busca gulosa semântica, controle de ciclos e detecção antecipada de vitória).
- `Main/Coletar_links_random.py`: Coletor estratificado que constrói um pool balanceado de páginas (`Grande`, `Medio` e `Pequeno`) usando artigos populares, `Special:Random` e `Special:RandomInCategory/Good_articles`.
- `Main/Testes_automatizados.py`: Pipeline de benchmark incremental, salvamento de métricas em JSON e geração automatizada dos gráficos.
- `links_para_teste_categorizados.csv`: Base categorizada de URLs utilizada no sorteio das partidas.
- `dados_speedrun.json`: Registro completo das 200 partidas executadas no benchmark.
- `assets/`: Gráficos gerados a partir dos experimentos.

## Engenharia e Desafios Técnicos
- **Inteligência Semântica:** Uso do modelo SBERT (`all-MiniLM-L6-v2`) para calcular a distância de cosseno entre a descrição do alvo (título + primeiro parágrafo) e o contexto textual de cada link da página atual, mantendo o modelo em cache na memória entre partidas.
- **Scraping Resiliente e Otimizado:** Reutilização de conexões TCP/TLS via `requests.Session()`, parsing com `lxml` (com fallback para `html.parser`), cache de contexto por elemento pai e substituição de seletores CSS por travessia direta de DOM (`find`), evitando falhas em páginas muito extensas.
- **Normalização e Detecção Antecipada:** Tratamento de redirecionamentos canônicos da Wikipedia, remoção de âncoras de seção (`#`), filtro de páginas administrativas e checagem imediata do link alvo antes da etapa de inferência neural.
- **Amostragem Estratificada:** Os artigos foram classificados pelo número de links internos válidos (`Grande`: ≥ 800, `Medio`: 500–799, `Pequeno`: < 500), garantindo no mínimo **16 partidas por célula** na matriz 3×3 (origem × destino) para evitar vieses de amostra pequena.

## Resultados
O benchmark final contou com **200 partidas únicas** (limite de 30 passos por partida), alcançando **148 vitórias (74,0% de taxa de sucesso geral)**.

### Principais Análises
- **O destino dita a dificuldade muito mais do que a origem:** Agrupando por categoria de destino, a taxa de sucesso cai de **92,0% (92/100)** em alvos `Grande` para **68,0% (34/50)** em alvos `Medio` e **44,0% (22/50)** em alvos `Pequeno`.
- **Facilidade de escape em páginas pequenas:** Mesmo largando em artigos pequenos e nichados, o bot manteve **100% de acerto (17/17)** ao buscar alvos grandes, pois em poucos cliques alcança *hubs* altamente conectados (países, períodos históricos ou temas amplos).
- **Limite estrutural da busca gulosa:** Em alvos `Pequeno` sorteados aleatoriamente (baixo *in-degree*, com poucas páginas apontando diretamente para eles), o agente aproxima-se rapidamente da vizinhança temática correta, mas pode ficar preso em ótimos locais até atingir o limite de 30 passos — cenário em que `Pequeno → Pequeno` registrou **31% (5/16)**.

![Taxa de Sucesso](assets/heatmap_sucesso.png)
![Distribuição do Número de Passos](assets/grafico_passos.png)
![Distribuição de Tempo Total](assets/grafico_tempo_total.png)

## Como Rodar

1. Clone o repositório:
   ```bash
   git clone [https://github.com/Watilas/Wikipedia-Speedrun-Bot.git](https://github.com/Watilas/Wikipedia-Speedrun-Bot.git)
   cd Wikipedia-Speedrun-Bot