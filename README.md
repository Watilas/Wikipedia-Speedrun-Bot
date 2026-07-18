# Wikipedia Speedrun Bot

Um agente de navegação autônoma inteligente projetado para encontrar o caminho mais curto entre dois artigos da Wikipedia utilizando **processamento de linguagem natural (NLP)** e **embeddings semânticos**.

## Sobre o Projeto
O objetivo deste bot é simular o desafio "Wikipedia Speedrun", onde o agente deve navegar pelos hiperlinks da enciclopédia para chegar de uma página inicial até uma página de destino no menor número de passos possível.

Em vez de buscas cegas por palavras-chave, este bot "entende" o conteúdo de cada página através de vetores matemáticos, garantindo uma navegação com contexto semântico real.

## Estrutura do Projeto
* `Scraping.py`: Motor de extração resiliente de dados (domínio de HTML).
* `Jogador.py`: Lógica principal do agente de navegação.
* `Empeddings.py`: Classe responsável pela transformação de texto em vetores.
* `Testes_automatizados.py`: Script para coleta em lote e análise de performance.

## Engenharia e Desafios Técnicos
* **Inteligência Semântica:** Utilização do modelo SBERT (`all-MiniLm-L6-v2`) para cálculo de distância de cosseno entre o contexto dos links e o objetivo final, permitindo decisões baseadas em significado.

## Resultados
O bot demonstra alta eficiência na navegação baseada em hubs de categorias e análise semântica.

![Distribuição de Tempo Total](assets/grafico_tempo_total.png)
![Taxa de Sucesso](assets/heatmap_sucesso.png)

## Como Rodar
1. Clone este repositório:
   ```bash
   git clone [https://github.com/Watilas/Wikipedia-Speedrun-Bot.git](https://github.com/Watilas/Wikipedia-Speedrun-Bot.git)
