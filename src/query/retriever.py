from typing import List, Dict, Any
from qdrant_client.models import Filter, FieldCondition, MatchValue
from src.models.schemas import ProcessedQuery, SearchResult
from src.storage.client import get_qdrant_manager
from src.ingestion.embedder import get_embedder
from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

class Retriever:
    def __init__(self):
        self.qdrant = get_qdrant_manager()
        self.embedder = get_embedder()
    
    def build_filters(self, processed_query: ProcessedQuery) -> Filter:
        """Build Qdrant filters from query constraints"""
        conditions = []
        
        constraints = processed_query.constraints
        
        # Filter by method
        if 'method' in constraints:
            conditions.append(
                FieldCondition(
                    key="method",
                    match=MatchValue(value=constraints['method'])
                )
            )
        
        # Filter by auth requirement
        if 'auth_required' in constraints:
            conditions.append(
                FieldCondition(
                    key="auth_required",
                    match=MatchValue(value=constraints['auth_required'])
                )
            )
        
        # Exclude deprecated by default
        conditions.append(
            FieldCondition(
                key="deprecated",
                match=MatchValue(value=False)
            )
        )
        
        if conditions:
            return Filter(must=conditions)
        return None
    
    def retrieve(self, processed_query: ProcessedQuery) -> List[SearchResult]:
        """Retrieve relevant chunks"""
        logger.info(f"Retrieving for: {processed_query.expanded_query}")
        
        # Generate query embedding
        query_embedding = self.embedder.embed_query(processed_query.expanded_query)
        
        # Build filters
        filters = self.build_filters(processed_query)
        
        # Search both collections
        endpoint_results = self.qdrant.search(
            collection_name=settings.QDRANT_COLLECTION_ENDPOINTS,
            query_vector=query_embedding.tolist(),
            limit=settings.RETRIEVAL_TOP_K,
            filters=filters
        )
        
        api_results = self.qdrant.search(
            collection_name=settings.QDRANT_COLLECTION_APIS,
            query_vector=query_embedding.tolist(),
            limit=settings.RETRIEVAL_TOP_K // 2,
            filters=None  # API-level has different schema
        )
        
        # Combine and convert to SearchResult
        all_results = []
        
        for result in endpoint_results:
            all_results.append(SearchResult(
                chunk_id=result['id'],
                score=result['score'],
                chunk_type='endpoint',
                service_name=result['payload'].get('service_name', 'Unknown'),
                metadata=result['payload'],
                chunk_text=result['payload'].get('chunk_text', '')
            ))
        
        for result in api_results:
            all_results.append(SearchResult(
                chunk_id=result['id'],
                score=result['score'],
                chunk_type='api',
                service_name=result['payload'].get('service_name', 'Unknown'),
                metadata=result['payload'],
                chunk_text=result['payload'].get('chunk_text', '')
            ))
        
        # Sort by score
        all_results.sort(key=lambda x: x.score, reverse=True)
        
        logger.info(f"Retrieved {len(all_results)} results")
        return all_results[:settings.RETRIEVAL_TOP_K]