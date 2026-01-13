import uuid
from typing import List, Dict, Any
from src.models.schemas import Chunk, ChunkType, EndpointMetadata, APIMetadata
from src.models.llm_manager import get_llm_manager
from src.ingestion.parser import APISpecParser
from src.utils.logger import get_logger

logger = get_logger(__name__)

class Chunker:
    def __init__(self):
        self.llm = get_llm_manager()
        self.parser = APISpecParser()
    
    def create_endpoint_chunk(
        self,
        service_info: Dict[str, Any],
        endpoint: Dict[str, Any],
    ) -> Chunk:
        """Create chunk for single endpoint"""
        
        # Use LLM to extract metadata
        llm_output = self.llm.extract_endpoint_metadata(
            service_name=service_info['service_name'],
            method=endpoint['method'],
            path=endpoint['path'],
            summary=endpoint['summary'],
            description=endpoint['description'],
        )
        
        # Fallback to basic extraction if LLM fails
        if not llm_output:
            llm_output = {
                'verbs': [],
                'entities': [],
                'intent': endpoint['summary'] or endpoint['description'] or 'No description',
            }
        
        # Normalize entities to list of strings (handle cases where LLM returns objects)
        def normalize_entities(entities):
            if not isinstance(entities, list):
                return []
            normalized = []
            for entity in entities:
                if isinstance(entity, str):
                    normalized.append(entity)
                elif isinstance(entity, dict):
                    # Extract name or first string value from dict
                    if 'name' in entity:
                        normalized.append(str(entity['name']))
                    else:
                        # Try to find any string value
                        for value in entity.values():
                            if isinstance(value, str):
                                normalized.append(value)
                                break
            return normalized
        
        # Create metadata
        metadata = EndpointMetadata(
            service_name=service_info['service_name'],
            version=service_info['version'],
            path=endpoint['path'],
            method=endpoint['method'],
            verbs=llm_output.get('verbs', []),
            entities=normalize_entities(llm_output.get('entities', [])),
            intent=llm_output.get('intent', endpoint['summary'] or endpoint['description'] or 'No description'),
            tags=endpoint.get('tags', []),
            auth_required=len(endpoint.get('security', [])) > 0,
            auth_type='OAuth2' if endpoint.get('security') else None,
            deprecated=endpoint.get('deprecated', False)
        )
        
        # Create chunk text
        chunk_text = f"""Intent: {llm_output.get('intent', 'N/A')}
Service: {service_info['service_name']}
Endpoint: {endpoint['method']} {endpoint['path']}
Summary: {endpoint['summary']}
Capabilities: {', '.join(llm_output.get('verbs', []))}
Entities: {', '.join(llm_output.get('entities', []))}"""
        
        return Chunk(
            chunk_id=str(uuid.uuid4()),
            chunk_type=ChunkType.ENDPOINT,
            chunk_text=chunk_text,
            metadata=metadata.model_dump()
        )
    
    def create_api_chunk(
        self,
        service_info: Dict[str, Any],
        endpoints: List[Dict[str, Any]],
        endpoint_chunks: List[Chunk]
    ) -> Chunk:
        """Create API-level chunk"""
        
        # Collect endpoint intents
        endpoint_intents = [
            chunk.chunk_text.split('Intent: ')[1].split('\\n')[0]
            for chunk in endpoint_chunks
            if 'Intent:' in chunk.chunk_text
        ]
        
        # Collect all tags
        all_tags = set()
        for endpoint in endpoints:
            all_tags.update(endpoint.get('tags', []))
        
        # Use LLM to extract API-level metadata
        llm_output = self.llm.extract_api_metadata(
            service_name=service_info['service_name'],
            description=service_info['description'],
            endpoint_intents=endpoint_intents,
            tags=list(all_tags)
        )
        
        # Fallback
        if not llm_output:
            llm_output = {
                'domain': 'General',
                'capabilities': list(all_tags)[:5],
                'summary': service_info['description'] or 'No description available',
                'resource_types': []
            }
        
        # Create metadata
        metadata = APIMetadata(
            service_name=service_info['service_name'],
            version=service_info['version'],
            domain=llm_output.get('domain', 'General'),
            capabilities=llm_output.get('capabilities', []),
            resource_types=llm_output.get('resource_types', []),
            base_path=service_info['base_path'],
            tags=list(all_tags)
        )
        
        # Create chunk text
        chunk_text = f"""Service: {service_info['service_name']}
Domain: {llm_output.get('domain', 'General')}
Summary: {llm_output.get('summary', 'N/A')}
Capabilities: {', '.join(llm_output.get('capabilities', []))}
Resources: {', '.join(llm_output.get('resource_types', []))}"""
        
        return Chunk(
            chunk_id=str(uuid.uuid4()),
            chunk_type=ChunkType.API,
            chunk_text=chunk_text,
            metadata=metadata.model_dump()
        )
    
    def process_spec(self, parsed_spec: Dict[str, Any]) -> List[Chunk]:
        """Process a parsed spec and return all chunks"""
        chunks = []
        
        service_info = parsed_spec['service_info']
        endpoints = parsed_spec['endpoints']
        format_type = parsed_spec.get('format_type', 'openapi')
        
        logger.info(f"Processing {service_info['service_name']}: {len(endpoints)} endpoints")
        
        # Create endpoint chunks
        endpoint_chunks = []
        for endpoint in endpoints:
            try:
                chunk = self.create_endpoint_chunk(service_info, endpoint, format_type=format_type)
                endpoint_chunks.append(chunk)
                chunks.append(chunk)
            except Exception as e:
                logger.error(f"Failed to create endpoint chunk: {e}")
        
        # Create API-level chunk
        try:
            api_chunk = self.create_api_chunk(service_info, endpoints, endpoint_chunks)
            chunks.append(api_chunk)
        except Exception as e:
            logger.error(f"Failed to create API chunk: {e}")
        
        return chunks