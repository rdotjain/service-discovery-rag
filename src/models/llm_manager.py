import json
from typing import List, Dict, Any, Optional
import httpx
from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

class LLMManager:
    def __init__(self):
        self.llama_url = settings.LLAMA_URL
        logger.info(f"Initializing LLM with llama.cpp server at: {self.llama_url}")
        
        # Verify connection to llama.cpp server
        try:
            # Try to check if server is reachable
            with httpx.Client(timeout=5.0) as client:
                response = client.get(f"{self.llama_url}/health", timeout=2.0)
                if response.status_code == 200:
                    logger.info("Successfully connected to llama.cpp server")
                else:
                    logger.warning(f"llama.cpp server returned status {response.status_code}")
        except httpx.RequestError as e:
            logger.warning(f"Could not verify llama.cpp connection: {e}. Make sure llama.cpp server is running on {self.llama_url}")
        except Exception as e:
            logger.warning(f"Unexpected error checking llama.cpp connection: {e}")
    
    def _generate(self, prompt: str, max_tokens: int = None, temperature: float = None) -> str:
        """Generate text using llama.cpp server"""
        try:
            # Format prompt for Mistral instruct model
            formatted_prompt = f"<s>[INST] {prompt} [/INST]"
            
            # Prepare request parameters
            max_new_tokens = max_tokens or settings.LLM_MAX_TOKENS
            temp = temperature or settings.LLM_TEMPERATURE
            
            # llama.cpp server API payload
            payload = {
                "prompt": formatted_prompt,
                "n_predict": max_new_tokens,
                "temperature": temp,
                "stop": ["[/INST]", "</s>", "<s>"],
                "stream": False
            }
            
            # Make HTTP request to llama.cpp server
            with httpx.Client(timeout=120.0) as client:
                response = client.post(
                    f"{self.llama_url}/completion",
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                response.raise_for_status()
                
                result = response.json()
                
                # Extract content from response
                # llama.cpp returns content in 'content' field
                generated_text = result.get("content", "")
                
                # Extract only the generated part (after [/INST])
                if "[/INST]" in generated_text:
                    generated_text = generated_text.split("[/INST]")[-1].strip()
                
                return generated_text.strip()
        except httpx.RequestError as e:
            logger.error(f"llama.cpp server request failed: {e}")
            raise
        except httpx.HTTPStatusError as e:
            logger.error(f"llama.cpp server returned error: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"llama.cpp generation failed: {e}")
            raise
    
    def extract_json(self, text: str) -> Optional[Dict[str, Any]]:
        """Extract JSON from LLM response"""
        try:
            # Try to find JSON in the response
            start = text.find('{')
            end = text.rfind('}') + 1
            if start != -1 and end != 0:
                json_str = text[start:end]
                return json.loads(json_str)
        except Exception as e:
            logger.error(f"Failed to extract JSON: {e}")
        return None
    
    def extract_endpoint_metadata(
        self,
        service_name: str,
        method: str,
        path: str,
        summary: str,
        description: str,
    ) -> Optional[Dict[str, Any]]:

        """Extract metadata from endpoint using LLM"""
        
        prompt = f"""You are an API documentation analyzer. Extract structured metadata from this endpoint. Return valid JSON only.

Service: {service_name}
Endpoint: {method} {path}
Summary: {summary}
Description: {description}


Output JSON with:
- verbs: array of strings (action verbs describing what this endpoint does, e.g., ["Create", "Update", "Delete"])
- entities: array of strings ONLY (domain object names as simple strings, e.g., ["account", "user", "payment"], NOT objects or dictionaries)
- intent: single clear sentence describing the endpoint's purpose

Example valid JSON output:
{{
  "verbs": ["Create"],
  "entities": ["account access consent", "endpoint"],
  "intent": "Create a new account access consent object"
}}

CRITICAL: You MUST return complete, valid JSON with all opening braces closed. Do not truncate the response. Return the full JSON object."""

        try:
            response = self._generate(prompt, max_tokens=1024)
            logger.debug(f"LLM response: {response}")
            return self.extract_json(response)
        except Exception as e:
            logger.error(f"Endpoint metadata extraction failed: {e}")
            raise
    
    def extract_api_metadata(
        self,
        service_name: str,
        description: str,
        endpoint_intents: List[str],
        tags: List[str]
    ) -> Optional[Dict[str, Any]]:
        """Extract API-level metadata using LLM"""
        
        prompt = f"""You are an API documentation analyzer. Extract high-level metadata from this API service.

Service: {service_name}
Description: {description}
Endpoint Intents:
{chr(10).join(f"- {intent}" for intent in endpoint_intents[:20])}
Tags: {', '.join(tags)}

Output JSON with:
- domain: primary domain (e.g., "Identity Management", "Messaging")
- capabilities: list of high-level capabilities
- summary: 2-3 sentence service overview
- resource_types: main resources the API manages

CRITICAL: You MUST return complete, valid JSON with all opening braces closed. Do not truncate the response. Return the full JSON object."""

        try:
            response = self._generate(prompt, max_tokens=1024)
            return self.extract_json(response)
        except Exception as e:
            logger.error(f"API metadata extraction failed: {e}")
            return None
    
    def process_query(self, query: str) -> Optional[Dict[str, Any]]:
        """Process user query to extract intent and metadata"""
        
        prompt = f"""Analyze this API search query and extract structured information.

Query: {query}

Output valid JSON with:
- expanded_query: a single, clear, expanded query string optimized for semantic search
- constraints: any technical requirements (method, auth type, etc.)

Synonyms to consider:
- create → POST, insert, add, register
- auth → authentication, authorization, OAuth, JWT
- user → account, profile, identity

CRITICAL: You MUST return complete, valid JSON with all opening braces closed. Do not truncate the response. Return the full JSON object."""

        try:
            response = self._generate(prompt, max_tokens=1024)
            logger.debug(f"LLM response: {response}")
            return self.extract_json(response)
        except Exception as e:
            logger.error(f"Query processing failed: {e}")
            return None
    
    def generate_response(
        self,
        query: str,
        processed_query: Dict[str, Any],
        results: List[Dict[str, Any]]
    ) -> str:
        """Generate final response using LLM"""
        
        results_text = "\\n".join([
            f"{i+1}. {r['service_name']} - {r.get('path', 'N/A')} - Score: {r['score']:.2f}"
            for i, r in enumerate(results[:5])
        ])
        
        prompt = f"""Generate a response for this API search query.

User Query: {query}
Processed Intent: {processed_query.get('intent', 'N/A')}

Top Matching APIs:
{results_text}

Instructions:
1. Start with a direct answer (yes/no + count)
2. List top 3-5 matches with:
   - Service name and version
   - What it does
   - Match confidence (High if >0.8, Medium if >0.6, else Low)
3. Provide a curl example for the best match if available
4. If no perfect match, suggest alternatives

Be concise and developer-focused."""

        try:
            response = self._generate(prompt, max_tokens=1024)
            return response
        except Exception as e:
            logger.error(f"Response generation failed: {e}")
            return "Error generating response. Please try again."

# Singleton instance
_llm_manager = None

def get_llm_manager() -> LLMManager:
    global _llm_manager
    if _llm_manager is None:
        _llm_manager = LLMManager()
    return _llm_manager