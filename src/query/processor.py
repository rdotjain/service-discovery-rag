from typing import Dict, Any
from src.models.schemas import ProcessedQuery, QueryIntent
from src.models.llm_manager import get_llm_manager
from src.utils.logger import get_logger

logger = get_logger(__name__)

class QueryProcessor:
    def __init__(self):
        self.llm = get_llm_manager()
    
    def classify_query_type(self, query_data: Dict[str, Any]) -> QueryIntent:
        """Classify query into types"""
        query_lower = query_data.get('expanded_query', '').lower()
        
        # Technical keywords
        if any(word in query_lower for word in ['post', 'get', 'put', 'delete', 'endpoint', 'path']):
            return QueryIntent.TECHNICAL
        
        # Resource keywords
        if any(word in query_lower for word in ['user', 'account', 'profile', 'order', 'product']):
            return QueryIntent.RESOURCE
        
        # Workflow keywords
        if any(word in query_lower for word in ['flow', 'process', 'workflow', 'integrate']):
            return QueryIntent.WORKFLOW
        
        return QueryIntent.FUNCTIONAL
    
    def process(self, query: str) -> ProcessedQuery:
        """Process user query"""
        logger.info(f"Processing query: {query}")
        
        # Use LLM to extract query components
        llm_output = self.llm.process_query(query)
        
        if not llm_output:
            logger.warning("LLM query processing failed, using fallback")
            llm_output = {
                'expanded_query': query,
                'constraints': {}
            }
        
        # Classify query type
        query_type = self.classify_query_type(llm_output)
        
        # Extract constraints
        constraints = llm_output.get('constraints', {})
        if 'POST' in query.upper():
            constraints['method'] = 'POST'
        if 'GET' in query.upper():
            constraints['method'] = 'GET'
        if any(word in query.lower() for word in ['auth', 'authenticated', 'secure']):
            constraints['auth_required'] = True
        
        processed = ProcessedQuery(
            query_type=query_type,
            constraints=constraints,
            expanded_query=llm_output.get('expanded_query', query)
        )
        
        logger.info(f"Query type: {query_type}, Query: {processed.expanded_query}")
        return processed