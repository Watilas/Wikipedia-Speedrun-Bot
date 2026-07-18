from sentence_transformers import SentenceTransformer
import time

class SBERT_Encoder:
    """
    Esta classe é responsável por traduzir palavras/frases humanas 
    para 'Embeddings' (Arrays de 384 dimensões que o computador entende).
    """
    def __init__(self):
        start = time.perf_counter()

        #carregando nosso modelo de embedding
        self.model = SentenceTransformer("sentence-transformers/all-MiniLm-L6-v2")

    def encode(self, textos):
        #Transforma uma string (ou lista de strings) em um vetor matemático.
        return self.model.encode(textos, convert_to_tensor=False, normalize_embeddings=True)

    def calcular_distancia(self, emb_alvo, emb_candidatos):
        """
        Calcula a distância semântica entre dois textos.
        0.0 = Significado idêntico
        1.0 = Nenhuma relação
        2.0 = Opostos
        """
        return 1.0 - (emb_candidatos @ emb_alvo)