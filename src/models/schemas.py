from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum

class ChunkType(str, Enum):
    ENDPOINT = "endpoint"
    API = "api"

class HTTPMethod(str, Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    OPTIONS = "OPTIONS"
    HEAD = "HEAD"

class EndpointMetadata(BaseModel):
    service_name: str
    version: str
    path: str
    method: HTTPMethod
    verbs: List[str] = Field(default_factory=list)
    entities: List[str] = Field(default_factory=list)
    intent: str
    tags: List[str] = Field(default_factory=list)
    auth_required: bool = False
    auth_type: Optional[str] = None
    deprecated: bool = False

class APIMetadata(BaseModel):
    service_name: str
    version: str
    domain: str
    capabilities: List[str] = Field(default_factory=list)
    resource_types: List[str] = Field(default_factory=list)
    base_path: str
    tags: List[str] = Field(default_factory=list)

class Chunk(BaseModel):
    chunk_id: str
    chunk_type: ChunkType
    chunk_text: str
    metadata: Dict[str, Any]

class LLMExtractionOutput(BaseModel):
    verbs: List[str]
    entities: List[str]
    intent: str

class APILevelExtractionOutput(BaseModel):
    domain: str
    capabilities: List[str]
    summary: str
    resource_types: List[str]

class QueryIntent(str, Enum):
    FUNCTIONAL = "functional"
    TECHNICAL = "technical"
    RESOURCE = "resource"
    WORKFLOW = "workflow"

class ProcessedQuery(BaseModel):
    query_type: QueryIntent
    constraints: Dict[str, Any] = Field(default_factory=dict)
    expanded_query: str

class SearchResult(BaseModel):
    chunk_id: str
    score: float
    chunk_type: ChunkType
    service_name: str
    metadata: Dict[str, Any]
    chunk_text: str

class FinalResponse(BaseModel):
    answer: str
    confidence: str  # High, Medium, Low
    results: List[Dict[str, Any]]
    suggestions: Optional[str] = None