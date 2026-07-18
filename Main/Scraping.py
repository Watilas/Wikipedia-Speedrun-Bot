import requests
from bs4 import BeautifulSoup
import time

url = "https://en.wikipedia.org/wiki/Georgia_Tech_Center_for_Music_Technology"
headers = {
    "Acess-Control-Allow-Origin": "*",

    "Acess-Control-Allow-Methods": "GET",

    "Acess-Control-Allow-Max-Age": "3600",

    "User-Agent": "Mozilla/5.0 (x11, ubuntu; Linux x86_64; rv:52.0) Gecko/20100101 Firefox/52.0",
}

palavras_ruins = ["File:","Template:","Category:","Help:","Wikipedia:", "Special:", "(disambiguation)", "redlink=1"]

 # função para pegar os HTML da Wikipedia
def pegar_HTML(url, return_url=False, delay=1):
    #diminuir o numero request para a página
    time.sleep(delay)

    # Pega o arquivo HTML do Wikipedia
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
    except Exception as e:
        print(f"\nErro ao acessar a página: {e}")
        raise e

    conteudo = BeautifulSoup(response.text, "html.parser")

    if return_url:
        # procura a URL "real"
        tag_canonica = conteudo.find("link", {"rel": "canonical"})

        if tag_canonica and tag_canonica.get('href'):           
            return conteudo, tag_canonica['href']
        else:
            return conteudo
    return conteudo

def link_limpo(link):
    #testa se o link é valido
    for palavra_chave in palavras_ruins:
        if palavra_chave in link:
            return False    
    return True

            
def pegar_todos_links_validos(conteudo_txt, contexto=20):
    main = conteudo_txt.find(id="bodyContent")
    if not main:
        main = conteudo_txt

    links = []
    visto = set() 
    todos_os_links = main.find_all("a")
    
    # Contadores para sabermos onde os links estão morrendo
    morreu_no_href = 0
    morreu_na_rota = 0
    morreu_na_palavra_ruim = 0
    
    for a in todos_os_links:
        href = a.get("href")
        
        # Filtro 1: Não tem href
        if not href:
            morreu_no_href += 1
            continue
        
        # Filtro 2: Não é rota da wiki
        valido = (
            href.startswith('/wiki/') or 
            href.startswith('//en.wikipedia.org/wiki/') or 
            href.startswith('https://en.wikipedia.org/wiki/')
        )
        if not valido:
            morreu_na_rota += 1
            continue
            
        # Filtro 3: Palavras ruins ou duplicado
        if href in visto or not link_limpo(href):
            morreu_na_palavra_ruim += 1
            continue
            
        texto_link = a.get_text(strip=True)
        
        # Filtro Oculto: O link não tem texto (é uma imagem, por exemplo)
        if not texto_link:
            continue
            
        item = {
            'href': href,
            'texto': texto_link,
        }

        # Extração de contexto com segurança
        if a.parent:
            frases = a.parent.get_text(strip=False).split(".")
            for frase in frases:
                if item['texto'] in frase:
                    item['contexto'] = " ".join(frase.split())
                    break
        
        links.append(item)
        visto.add(href)
        
    return links