import re
import ast
import os
from typing import Dict, List, Any, Optional
from pathlib import Path

class CodeEditor:
    def __init__(self):
        self.csharp_patterns = {
            "using_statement": r"using\s+([^;]+);",
            "namespace": r"namespace\s+([^{]+)",
            "class_declaration": r"class\s+(\w+)",
            "method_declaration": r"(public|private|protected|internal)?\s*(static)?\s*(\w+)\s+(\w+)\s*\(",
            "variable_declaration": r"(\w+)\s+(\w+)\s*=",
            "property_declaration": r"(public|private|protected|internal)?\s*(\w+)\s+(\w+)\s*{\s*get;\s*set;\s*}"
        }
    
    def extract_file_paths_from_error(self, error_message: str) -> List[str]:
        file_patterns = [
            r"([A-Za-z]:\\[^:]+\.cs)",
            r"(/[^:]+\.cs)",
            r"(\./[^:]+\.cs)",
            r"([^:]+\.cs)"
        ]
        
        file_paths = []
        for pattern in file_patterns:
            matches = re.findall(pattern, error_message)
            file_paths.extend(matches)
        
        return [path.strip() for path in file_paths if path.strip()]
    
    def find_potential_files_to_fix(self, repo_path: str, parsed_errors: Dict[str, Any]) -> List[str]:
        potential_files = []
        
        for error in parsed_errors.get("errors", []):
            error_type = error.get("type", "")
            error_message = error.get("message", "")
            
            if error_type in ["compilation_error", "syntax_error"]:
                file_paths = self.extract_file_paths_from_error(error_message)
                potential_files.extend(file_paths)
            
            elif error_type == "missing_reference":
                missing_refs = self.extract_missing_references(error_message)
                files_with_refs = self.find_files_with_references(repo_path, missing_refs)
                potential_files.extend(files_with_refs)
        
        return list(set(potential_files))
    
    def extract_missing_references(self, error_message: str) -> List[str]:
        pattern = r"The type or namespace name '([^']+)' could not be found"
        matches = re.findall(pattern, error_message)
        return matches
    
    def find_files_with_references(self, repo_path: str, references: List[str]) -> List[str]:
        files_with_refs = []
        
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                if file.endswith('.cs'):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        for ref in references:
                            if ref in content:
                                files_with_refs.append(file_path)
                                break
                    except Exception:
                        continue
        
        return files_with_refs
    
    def apply_fix(self, original_content: str, modified_code: str, fix_description: str) -> Dict[str, Any]:
        try:
            if not modified_code or modified_code.strip() == "":
                return {"success": False, "error": "No modified code provided"}
            
            changes = self._analyze_changes(original_content, modified_code)
            
            return {
                "success": True,
                "modified_content": modified_code,
                "changes": changes
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _analyze_changes(self, original: str, modified: str) -> List[Dict[str, Any]]:
        changes = []
        
        original_lines = original.split('\n')
        modified_lines = modified.split('\n')
        
        for i, (orig_line, mod_line) in enumerate(zip(original_lines, modified_lines)):
            if orig_line != mod_line:
                changes.append({
                    "line_number": i + 1,
                    "original": orig_line,
                    "modified": mod_line,
                    "change_type": "modified"
                })
        
        if len(modified_lines) > len(original_lines):
            for i in range(len(original_lines), len(modified_lines)):
                changes.append({
                    "line_number": i + 1,
                    "original": "",
                    "modified": modified_lines[i],
                    "change_type": "added"
                })
        
        return changes
    
    def validate_csharp_syntax(self, code: str) -> Dict[str, Any]:
        try:
            lines = code.split('\n')
            issues = []
            
            for i, line in enumerate(lines, 1):
                line = line.strip()
                
                if line.startswith('using ') and not line.endswith(';'):
                    issues.append({
                        "line": i,
                        "issue": "Missing semicolon after using statement",
                        "severity": "error"
                    })
                
                if '{' in line and '}' not in line:
                    brace_count = line.count('{') - line.count('}')
                    if brace_count > 0:
                        issues.append({
                            "line": i,
                            "issue": "Unmatched opening brace",
                            "severity": "warning"
                        })
            
            return {
                "valid": len(issues) == 0,
                "issues": issues
            }
            
        except Exception as e:
            return {
                "valid": False,
                "issues": [{"line": 0, "issue": f"Syntax validation error: {str(e)}", "severity": "error"}]
            }
    
    def add_missing_using_statement(self, code: str, namespace: str) -> str:
        if f"using {namespace};" in code:
            return code
        
        using_statements = []
        other_lines = []
        
        lines = code.split('\n')
        for line in lines:
            if line.strip().startswith('using '):
                using_statements.append(line)
            else:
                other_lines.append(line)
        
        using_statements.append(f"using {namespace};")
        using_statements.sort()
        
        return '\n'.join(using_statements + other_lines)
    
    def fix_missing_semicolon(self, code: str) -> str:
        lines = code.split('\n')
        fixed_lines = []
        
        for line in lines:
            stripped = line.strip()
            if (stripped.startswith('using ') or 
                stripped.startswith('public ') or 
                stripped.startswith('private ') or
                stripped.startswith('protected ') or
                stripped.startswith('internal ')) and not stripped.endswith(';') and not stripped.endswith('{'):
                line = line.rstrip() + ';'
            fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
