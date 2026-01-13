from typing import List, Tuple
from sentence_transformers import CrossEncoder
from src.models.schemas import SearchResult
from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

class Reranker:
    def __init__(self):
        logger.info(f"Loading reranker model: {settings.RERANKER_MODEL}")
        self.model = CrossEncoder(settings.RERANKER_MODEL)
    
    def rerank(
        self,
        query: str,
        results: List[SearchResult]
    ) -> List[SearchResult]:
        """Rerank results using cross-encoder"""
        if not results:
            return results
        
        logger.info(f"Reranking {len(results)} results")
        
        # Prepare pairs
        pairs = [(query, result.chunk_text) for result in results]
        
        # Get scores
        scores = self.model.predict(pairs, batch_size=settings.RERANKER_BATCH_SIZE)
        
        # Apply boosting
        boosted_scores = []
        for i, (result, score) in enumerate(zip(results, scores)):
            boost = 0.0
            
            # Exact path/method match boost
            if result.chunk_type == 'endpoint':
                if result.metadata.get('path', '') in query:
                    boost += 0.2
                if result.metadata.get('method', '') in query.upper():
                    boost += 0.15
            
            # Recency boost (newer versions)
            version = result.metadata.get('version', '1.0.0')
            try:
                major = int(version.split('.')[0].replace('v', ''))
                if major >= 2:
                    boost += 0.1
            except:
                pass
            
            # Not deprecated boost
            if not result.metadata.get('deprecated', False):
                boost += 0.05
            
            boosted_scores.append(score + boost)
        
        # Sort by boosted scores
        sorted_pairs = sorted(
            zip(results, boosted_scores),
            key=lambda x: x[1],
            reverse=True
        )
        
        reranked = [result for result, _ in sorted_pairs]
        
        # Update scores
        for result, score in zip(reranked, [s for _, s in sorted_pairs]):
            result.score = float(score)
        
        logger.info(f"Returning top {settings.RERANK_TOP_K} reranked results")
        return reranked[:settings.RERANK_TOP_K]

# Singleton instance
_reranker = None

def get_reranker() -> Reranker:
    global _reranker
    if _reranker is None:
        _reranker = Reranker()
    return _reranker