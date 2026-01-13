import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from src.utils.logger import get_logger

logger = get_logger(__name__)

class APISpecParser:
    def __init__(self):
        pass
    
    def detect_format(self, spec: Dict[str, Any]) -> str:
        """Detect if spec is OpenAPI 3.x or Swagger 2.0"""
        if 'openapi' in spec:
            return 'openapi'
        elif 'swagger' in spec:
            return 'swagger'
        else:
            logger.warning("Unknown API spec format, defaulting to OpenAPI")
            return 'openapi'
    
    def parse_spec(self, spec_path: Path) -> Optional[Dict[str, Any]]:
        """Parse OpenAPI or Swagger JSON spec from file"""
        try:
            with open(spec_path, 'r') as f:
                spec = json.load(f)
            
            format_type = self.detect_format(spec)
            logger.info(f"Successfully parsed {format_type.upper()}: {spec_path.name}")
            return spec
        except Exception as e:
            logger.error(f"Failed to parse {spec_path}: {e}")
            return None
    
    def extract_service_info(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        """Extract service-level information (works for both OpenAPI and Swagger)"""
        info = spec.get('info', {})
        format_type = self.detect_format(spec)
        
        # OpenAPI 3.x uses 'servers', Swagger 2.0 uses 'basePath'
        if format_type == 'openapi':
            servers = spec.get('servers', [])
            base_path = servers[0].get('url', '') if servers else ''
        else:  # Swagger 2.0
            base_path = spec.get('basePath', '')
        
        return {
            'service_name': info.get('title', 'Unknown'),
            'version': info.get('version', '1.0.0'),
            'description': info.get('description', ''),
            'base_path': base_path,
        }
    
    def extract_endpoints(self, spec: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract all endpoints from spec (works for both OpenAPI and Swagger)"""
        endpoints = []
        paths = spec.get('paths', {})
        format_type = self.detect_format(spec)
        
        for path, path_item in paths.items():
            for method, operation in path_item.items():
                if method.upper() not in ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD']:
                    continue
                
                # Extract request body - different structure in OpenAPI vs Swagger
                request_body = {}
                if format_type == 'openapi':
                    request_body = operation.get('requestBody', {})
                else:  # Swagger 2.0
                    # In Swagger 2.0, request body is in parameters with in: "body"
                    parameters = operation.get('parameters', [])
                    for param in parameters:
                        if param.get('in') == 'body' and 'schema' in param:
                            request_body = {'schema': param.get('schema', {})}
                            break
                
                # Extract responses - normalize structure
                responses = operation.get('responses', {})
                
                endpoint = {
                    'path': path,
                    'method': method.upper(),
                    'summary': operation.get('summary', ''),
                    'description': operation.get('description', ''),
                    'operation_id': operation.get('operationId', ''),
                    'tags': operation.get('tags', []),
                    'parameters': operation.get('parameters', []),
                    'request_body': request_body,
                    'responses': responses,
                    'security': operation.get('security', []),
                }
                
                endpoints.append(endpoint)
        
        return endpoints

def parse_all_specs(specs_dir: Path) -> List[Dict[str, Any]]:
    """Parse all OpenAPI and Swagger specs in directory"""
    parser = APISpecParser()
    parsed_specs = []
    
    for spec_file in specs_dir.glob('**/*.json'):
        spec = parser.parse_spec(spec_file)
        if spec:
            service_info = parser.extract_service_info(spec)
            endpoints = parser.extract_endpoints(spec)
            format_type = parser.detect_format(spec)
            
            parsed_specs.append({
                'spec': spec,
                'service_info': service_info,
                'endpoints': endpoints,
                'file_path': spec_file,
                'format_type': format_type
            })
    
    logger.info(f"Parsed {len(parsed_specs)} specifications")
    return parsed_specs