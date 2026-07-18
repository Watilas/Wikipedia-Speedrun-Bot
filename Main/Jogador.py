import time
import numpy as np

from Scraping import pegar_HTML, pegar_todos_links_validos
from Empeddings import SBERT_Encoder

def jogador_speedrun(url_atual, url_alvo, limite_passos=30):
    #carregando o cerebro do nosso jogador
    tradutor = SBERT_Encoder()

    # Usa a função para baixar a página de destino
    conteudo_alvo = pegar_HTML(url_alvo, delay=1)
    
    # Extrai o título 
    titulo_h1 = conteudo_alvo.find(id="firstHeading")
    nome_alvo = titulo_h1.text if titulo_h1 else "Unknown Target"
    

    # Extrai o primeiro parágrafo de resumo
    primeiro_paragrafo = ""
    main_content = conteudo_alvo.select_one("div.mw-content-ltr.mw-parser-output")
    
    if main_content:
        # Pega todos os parágrafos diretos da página
        paragrafos = main_content.find_all("p")
        for p in paragrafos:
            texto_p = p.get_text(strip=True)
            if len(texto_p) > 20: 
                primeiro_paragrafo = texto_p
                break
                
    # Criando o contexto final do nosso alvo
    texto_alvo_completo = f"{nome_alvo}. {primeiro_paragrafo}"
    print("-" * 50)
    print(f"O alvo é:\n'{texto_alvo_completo[:200]}...'")
    print("-" * 50)
    
    # Faz o encode usando a sua função matemática[cite: 1]
    alvo_emb = tradutor.encode(texto_alvo_completo) #[cite: 1]

    visitados = set()
    passos = 0

    print("\n🚀 Iniciando o Speedrun!")
    print("-" * 50)

    # Iniciando o cronômetro oficial do speedrun
    tempo_inicio = time.perf_counter()

    while True:
        # Verificação do Limite de Passos
        if passos >= limite_passos:
            tempo_fim = time.perf_counter()
            tempo_total = tempo_fim - tempo_inicio
            print(f"Limite de {limite_passos} passos atingido! O bot se perdeu.")
            return passos, tempo_total, False
        
        passos += 1
        print(f"\n[{passos}] | Lendo página: {url_atual}")

        visitados.add(url_atual)

        #Baixando a URL
        try:
            conteudo_html = pegar_HTML(url_atual, delay=1)
        except Exception as e:
            tempo_fim = time.perf_counter()
            tempo_total = tempo_fim - tempo_inicio
            print(f"Erro ao acessar a página: {e}")
            return passos, tempo_total, False

        # Usando a função para extrair os dicionários de links válidos
        links_extraidos = pegar_todos_links_validos(conteudo_html)
        urls_para_clicar = []
        textos_para_analise = []
        
        for item in links_extraidos:
            href_cru = item['href']
            
            # 4. Tratamento de URL
            if href_cru.startswith("//"):
                url_completa = "https:" + href_cru

            elif href_cru.startswith("/wiki/"):
                url_completa = "https://en.wikipedia.org" + href_cru
                
            else:
                url_completa = href_cru
                
            
            # Filtro de segurança: só analisamos links que ainda não visitamos
            if url_completa not in visitados:
                urls_para_clicar.append(url_completa)
            
            # Pegamos o texto ou contexto para o bot analisar
                contexto_do_texto = item.get('contexto', item['texto'])
                textos_para_analise.append(contexto_do_texto)
        
        # Verificando Beco Sem Saída
        if not urls_para_clicar:
            tempo_fim = time.perf_counter()
            tempo_total = tempo_fim - tempo_inicio
            print("Beco sem saída! Não há links novos para explorar.")
            return passos, tempo_total, False

        urls_minusculas = [url.lower() for url in urls_para_clicar]
        #testando se nosso jogador já está no link certo
        if url_alvo.lower() in urls_minusculas:
            # Parando o cronômetro
            tempo_fim = time.perf_counter()
            tempo_total = tempo_fim - tempo_inicio

            # Calculando a média de tempo por página
            tempo_medio = tempo_total / passos

            print("-" * 50)
            print(f"🎉 VITÓRIA! Encontramos o link alvo em {passos} passos!")
            print(f"⏱️ Tempo total: {tempo_total:.2f} segundos")
            print(f"📊 Tempo médio por página: {tempo_medio:.2f} segundos")
            print(f"🔗 Link final alcançado: {url_alvo}")
            return passos, tempo_total, True
        
        #calculando o alvo mais perto do nosso link atual
        links_emb = tradutor.encode(textos_para_analise)
        distancias = tradutor.calcular_distancia(alvo_emb, links_emb)
        
        # Encontra a posição do link com a menor distância
        melhor_indice = np.argmin(distancias)
        
        url_escolhida = urls_para_clicar[melhor_indice]

        url_atual = url_escolhida

# --- ÁREA DE TESTE---
if __name__ == "__main__":
    INICIO = "https://en.wikipedia.org/wiki/John_F._Kennedy"
    ALVO = "https://en.wikipedia.org/wiki/Muhammad_Ali"

    jogador_speedrun(INICIO, ALVO)