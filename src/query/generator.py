from typing import List, Dict, Any
from src.models.schemas import ProcessedQuery, SearchResult, FinalResponse
from src.models.llm_manager import get_llm_manager
from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

class ResponseGenerator:
    def __init__(self):
        self.llm = get_llm_manager()
    
    def determine_confidence(self, top_score: float) -> str:
        """Determine confidence level"""
        if top_score > 0.8:
            return "High"
        elif top_score > 0.6:
            return "Medium"
        else:
            return "Low"
    
    def format_result(self, result: SearchResult) -> Dict[str, Any]:
        """Format single result for display"""
        formatted = {
            'service_name': result.service_name,
            'score': round(result.score, 3),
            'type': result.chunk_type,
        }
        
        if result.chunk_type == 'endpoint':
            formatted.update({
                'method': result.metadata.get('method'),
                'path': result.metadata.get('path'),
                'summary': result.chunk_text.split('\\n')[0] if result.chunk_text else '',
                'auth_required': result.metadata.get('auth_required', False),
            })
        else:
            formatted.update({
                'domain': result.metadata.get('domain'),
                'capabilities': result.metadata.get('capabilities', []),
            })
        
        return formatted
    
    def generate_curl_example(self, result: SearchResult) -> str:
        """Generate curl example for endpoint"""
        if result.chunk_type != 'endpoint':
            return ""
        
        method = result.metadata.get('method', 'GET')
        path = result.metadata.get('path', '')
        base_path = result.metadata.get('base_path', 'https://api.example.com')
        
        curl = f"curl -X {method} {base_path}{path}"
        
        if result.metadata.get('auth_required'):
            curl += " \\\n  -H 'Authorization: Bearer $TOKEN'"
        
        if method in ['POST', 'PUT', 'PATCH']:
            curl += " \\\n  -H 'Content-Type: application/json' \\\n  -d '{\"key\": \"value\"}'"
        
        return curl
    
    def generate(
        self,
        query: str,
        processed_query: ProcessedQuery,
        results: List[SearchResult]
    ) -> FinalResponse:
        """Generate final response"""
        logger.info("Generating final response")
        
        if not results:
            return FinalResponse(
                answer="No matching APIs found.",
                confidence="Low",
                results=[],
                suggestions="Try broadening your search or checking the query terms."
            )
        
        # Determine confidence
        confidence = self.determine_confidence(results[0].score)
        
        # Format top results
        formatted_results = [
            self.format_result(r) for r in results[:settings.FINAL_RESULTS]
        ]
        
        # Generate response using LLM
        llm_response = self.llm.generate_response(
            query=query,
            processed_query=processed_query.model_dump(),
            results=formatted_results
        )
        
        # Add curl example for best match if it's an endpoint
        if results[0].chunk_type == 'endpoint':
            curl_example = self.generate_curl_example(results[0])
            if curl_example:
                llm_response += f"\\n\\n**Example cURL:**\\n```bash\\n{curl_example}\\n```"
        
        return FinalResponse(
            answer=llm_response,
            confidence=confidence,
            results=formatted_results,
            suggestions=None
        )