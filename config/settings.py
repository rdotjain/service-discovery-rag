from pydantic_settings import BaseSettings
from pathlib import Path
from typing import Optional

class Settings(BaseSettings):
    # Paths
    PROJECT_ROOT: Path = Path(__file__).parent.parent
    DATA_DIR: Path = PROJECT_ROOT / "data"
    SPECS_DIR: Path = DATA_DIR / "specs"
    MODELS_DIR: Path = DATA_DIR / "models"
    QDRANT_STORAGE: Path = DATA_DIR / "qdrant_storage"
    LOG_DIR: Path = PROJECT_ROOT / "logs"
    
    # Qdrant
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION_ENDPOINTS: str = "api_endpoints"
    QDRANT_COLLECTION_APIS: str = "api_services"
    
    # Embedding Model
    EMBEDDING_MODEL: str = "BAAI/bge-large-en-v1.5"
    EMBEDDING_DIM: int = 1024
    EMBEDDING_BATCH_SIZE: int = 32
    
    # LLM Model (via llama.cpp server)
    LLM_MAX_TOKENS: int = 2048
    LLM_TEMPERATURE: float = 0.1
    LLAMA_URL: str = "http://127.0.0.1:8080"
    
    # Reranker
    RERANKER_MODEL: str = "BAAI/bge-reranker-base"
    RERANKER_BATCH_SIZE: int = 16
    
    # Search parameters
    RETRIEVAL_TOP_K: int = 5
    RERANK_TOP_K: int = 3
    FINAL_RESULTS: int = 3
    
    class Config:
        env_file = ".env"
        
settings = Settings()