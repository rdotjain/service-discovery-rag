import numpy as np
import torch
from typing import List
from sentence_transformers import SentenceTransformer
from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

class Embedder:
    def __init__(self):
        logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
        self.model = SentenceTransformer(settings.EMBEDDING_MODEL)
        if torch.backends.mps.is_available():
            self.model = self.model.to('mps')
            logger.info("Embedding model loaded on MPS")
        else:
            logger.info("Embedding model loaded on CPU")
        
    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for list of texts"""
        try:
            embeddings = self.model.encode(
                texts,
                batch_size=settings.EMBEDDING_BATCH_SIZE,
                show_progress_bar=True,
                normalize_embeddings=True  # L2 normalization
            )
            return embeddings
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            raise
    
    def embed_query(self, query: str) -> np.ndarray:
        """Generate embedding for single query"""
        return self.model.encode(query, normalize_embeddings=True)

# Singleton instance
_embedder = None

def get_embedder() -> Embedder:
    global _embedder
    if _embedder is None:
        _embedder = Embedder()
    return _embedder