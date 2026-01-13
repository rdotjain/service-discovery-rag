from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct,
    Filter, FieldCondition, MatchValue, SearchParams
)
from config.settings import settings
from src.models.schemas import Chunk
from src.utils.logger import get_logger

logger = get_logger(__name__)

class QdrantManager:
    def __init__(self):
        self.client = QdrantClient(
            url=settings.QDRANT_URL
        )
        self._ensure_collections()
    
    def _ensure_collections(self):
        """Create collections if they don't exist"""
        collections = [
            settings.QDRANT_COLLECTION_ENDPOINTS,
            settings.QDRANT_COLLECTION_APIS
        ]
        
        for collection_name in collections:
            if not self.client.collection_exists(collection_name):
                logger.info(f"Creating collection: {collection_name}")
                self.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=VectorParams(
                        size=settings.EMBEDDING_DIM,
                        distance=Distance.COSINE
                    )
                )
    
    def upsert_chunks(self, chunks: List[Chunk], embeddings: List[List[float]]):
        """Upsert chunks to appropriate collections"""
        endpoint_points = []
        api_points = []
        
        for chunk, embedding in zip(chunks, embeddings):
            point = PointStruct(
                id=chunk.chunk_id,
                vector=embedding,
                payload={
                    'chunk_text': chunk.chunk_text,
                    **chunk.metadata
                }
            )
            
            if chunk.chunk_type.value == 'endpoint':
                endpoint_points.append(point)
            else:
                api_points.append(point)
        
        # Upsert to collections
        if endpoint_points:
            self.client.upsert(
                collection_name=settings.QDRANT_COLLECTION_ENDPOINTS,
                points=endpoint_points
            )
            logger.info(f"Upserted {len(endpoint_points)} endpoint chunks")
        
        if api_points:
            self.client.upsert(
                collection_name=settings.QDRANT_COLLECTION_APIS,
                points=api_points
            )
            logger.info(f"Upserted {len(api_points)} API chunks")

    def search(
        self,
        collection_name: str,
        query_vector: List[float],
        limit: int = 10,
        filters: Optional[Filter] = None
    ) -> List[Dict[str, Any]]:
        """Search collection"""
        results = self.client.query_points(
            collection_name=collection_name,
            query=query_vector,
            limit=limit,
            query_filter=filters,
            with_payload=True
        ).points
        
        return [
            {
                'id': hit.id,
                'score': hit.score,
                'payload': hit.payload
            }
            for hit in results
        ]

# Singleton instance
_qdrant_manager = None

def get_qdrant_manager() -> QdrantManager:
    global _qdrant_manager
    if _qdrant_manager is None:
        _qdrant_manager = QdrantManager()
    return _qdrant_manager