import re
import requests
from typing import Dict, List, Any, Optional
import json

class ErrorParser:
    def __init__(self):
        self.unity_error_patterns = {
            "compilation_error": r"error CS\d+: (.+)",
            "missing_reference": r"error CS\d+: The type or namespace name '(.+)' could not be found",
            "syntax_error": r"error CS\d+: (.+)",
            "build_failure": r"Build completed with a result of 'Failed'",
            "test_failure": r"Test (.+) failed",
            "asset_error": r"error: (.+)",
            "script_error": r"Script error: (.+)"
        }
    
    def parse_unity_errors(self, log_url: str) -> Dict[str, Any]:
        try:
            if not log_url:
                return {"errors": [], "error_types": []}
            
            log_content = self._fetch_log_content(log_url)
            if not log_content:
                return {"errors": [], "error_types": []}
            
            errors = []
            error_types = set()
            
            for error_type, pattern in self.unity_error_patterns.items():
                matches = re.findall(pattern, log_content, re.MULTILINE | re.IGNORECASE)
                for match in matches:
                    errors.append({
                        "type": error_type,
                        "message": match if isinstance(match, str) else match[0],
                        "pattern": pattern
                    })
                    error_types.add(error_type)
            
            return {
                "errors": errors,
                "error_types": list(error_types),
                "total_errors": len(errors),
                "log_preview": log_content[:500] if log_content else ""
            }
            
        except Exception as e:
            return {
                "errors": [],
                "error_types": [],
                "error": f"Failed to parse errors: {str(e)}"
            }
    
    def _fetch_log_content(self, log_url: str) -> Optional[str]:
        try:
            response = requests.get(log_url, timeout=30)
            response.raise_for_status()
            return response.text
        except Exception:
            return None
    
    def extract_file_paths(self, error_log: str) -> List[str]:
        file_pattern = r"([A-Za-z]:\\[^:]+\.cs|/[^:]+\.cs|\./[^:]+\.cs)"
        matches = re.findall(file_pattern, error_log)
        return list(set(matches))
    
    def extract_line_numbers(self, error_log: str) -> List[int]:
        line_pattern = r"\((\d+),\d+\)"
        matches = re.findall(line_pattern, error_log)
        return [int(match) for match in matches]
    
    def categorize_error(self, error_message: str) -> str:
        error_message_lower = error_message.lower()
        
        if "compilation" in error_message_lower or "cs" in error_message_lower:
            return "compilation"
        elif "missing" in error_message_lower or "not found" in error_message_lower:
            return "missing_reference"
        elif "syntax" in error_message_lower:
            return "syntax"
        elif "test" in error_message_lower and "failed" in error_message_lower:
            return "test_failure"
        elif "asset" in error_message_lower:
            return "asset_error"
        else:
            return "unknown"
