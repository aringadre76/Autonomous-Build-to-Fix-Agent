import asyncio
import git
import os
import tempfile
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from pathlib import Path

from src.models.build_failure import BuildFailure, FixAttempt
from src.services.llm_service import LLMService
from src.services.code_editor import CodeEditor
from src.services.build_validator import BuildValidator
from src.services.git_service import GitService

class FixAgent:
    def __init__(self):
        self.llm_service = LLMService()
        self.code_editor = CodeEditor()
        self.build_validator = BuildValidator()
        self.git_service = GitService()
    
    async def attempt_fix(self, build_failure_id: int, db: Session) -> Dict[str, Any]:
        build_failure = db.query(BuildFailure).filter(BuildFailure.id == build_failure_id).first()
        if not build_failure:
            return {"success": False, "error": "Build failure not found"}
        
        if build_failure.status == "fixing":
            return {"success": False, "error": "Fix already in progress"}
        
        build_failure.status = "fixing"
        db.commit()
        
        attempt_number = len(build_failure.fix_attempts) + 1
        
        if attempt_number > 3:
            build_failure.status = "failed"
            db.commit()
            return {"success": False, "error": "Maximum fix attempts exceeded"}
        
        try:
            fix_attempt = FixAttempt(
                build_failure_id=build_failure_id,
                attempt_number=attempt_number
            )
            db.add(fix_attempt)
            db.commit()
            
            result = await self._execute_fix_attempt(build_failure, fix_attempt, db)
            
            fix_attempt.success = result["success"]
            fix_attempt.fix_description = result.get("fix_description", "")
            fix_attempt.files_changed = result.get("files_changed", [])
            fix_attempt.error_message = result.get("error_message", "")
            
            db.commit()
            
            if result["success"]:
                build_failure.status = "fixed"
            else:
                build_failure.status = "pending"
            
            db.commit()
            
            return result
            
        except Exception as e:
            build_failure.status = "failed"
            fix_attempt.success = False
            fix_attempt.error_message = str(e)
            db.commit()
            
            return {"success": False, "error": str(e)}
    
    async def _execute_fix_attempt(
        self, 
        build_failure: BuildFailure, 
        fix_attempt: FixAttempt,
        db: Session
    ) -> Dict[str, Any]:
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                repo_path = await self.git_service.clone_repository(
                    build_failure.repository_id,
                    build_failure.branch,
                    temp_dir
                )
                
                error_analysis = await self._analyze_errors(
                    build_failure.error_log,
                    build_failure.parsed_errors,
                    repo_path
                )
                
                if not error_analysis.get("fixable", True):
                    return {
                        "success": False,
                        "error_message": "Error not fixable by automated agent",
                        "fix_description": error_analysis.get("reason", "Complex error requiring manual intervention")
                    }
                
                files_to_fix = error_analysis.get("files_to_fix", [])
                fixes_applied = []
                
                for file_path in files_to_fix:
                    fix_result = await self._fix_file(file_path, error_analysis, repo_path)
                    if fix_result["success"]:
                        fixes_applied.append({
                            "file": file_path,
                            "changes": fix_result["changes"]
                        })
                
                if not fixes_applied:
                    return {
                        "success": False,
                        "error_message": "No fixes could be applied",
                        "fix_description": "Unable to automatically fix the identified issues"
                    }
                
                validation_result = await self.build_validator.validate_fix(
                    repo_path,
                    build_failure.failure_type
                )
                
                if validation_result["success"]:
                    await self.git_service.create_fix_branch(
                        repo_path,
                        f"fix/build-failure-{build_failure.id}-attempt-{fix_attempt.attempt_number}",
                        fixes_applied
                    )
                    
                    return {
                        "success": True,
                        "fix_description": error_analysis.get("fix_description", "Build failure fixed"),
                        "files_changed": [fix["file"] for fix in fixes_applied],
                        "validation_log": validation_result.get("log", "")
                    }
                else:
                    return {
                        "success": False,
                        "error_message": "Fix validation failed",
                        "fix_description": f"Applied fixes but validation failed: {validation_result.get('error', '')}"
                    }
                
        except Exception as e:
            return {
                "success": False,
                "error_message": f"Fix attempt failed: {str(e)}",
                "fix_description": "Unexpected error during fix attempt"
            }
    
    async def _analyze_errors(
        self, 
        error_log: str, 
        parsed_errors: Dict[str, Any],
        repo_path: str
    ) -> Dict[str, Any]:
        try:
            files_to_fix = []
            
            if parsed_errors.get("errors"):
                for error in parsed_errors["errors"]:
                    if error["type"] in ["compilation_error", "syntax_error", "missing_reference"]:
                        file_paths = self.code_editor.extract_file_paths_from_error(error["message"])
                        files_to_fix.extend(file_paths)
            
            if not files_to_fix:
                files_to_fix = self.code_editor.find_potential_files_to_fix(repo_path, parsed_errors)
            
            llm_analysis = await self.llm_service.generate_fix_suggestion(
                error_log,
                parsed_errors
            )
            
            return {
                "fixable": True,
                "files_to_fix": list(set(files_to_fix)),
                "fix_description": llm_analysis.get("fix_description", ""),
                "root_cause": llm_analysis.get("root_cause", ""),
                "confidence": llm_analysis.get("confidence", 0.5)
            }
            
        except Exception as e:
            return {
                "fixable": False,
                "reason": f"Error analysis failed: {str(e)}"
            }
    
    async def _fix_file(
        self, 
        file_path: str, 
        error_analysis: Dict[str, Any],
        repo_path: str
    ) -> Dict[str, Any]:
        try:
            full_file_path = os.path.join(repo_path, file_path)
            
            if not os.path.exists(full_file_path):
                return {"success": False, "error": f"File not found: {file_path}"}
            
            with open(full_file_path, 'r', encoding='utf-8') as f:
                file_content = f.read()
            
            llm_fix = await self.llm_service.generate_fix_suggestion(
                error_analysis.get("root_cause", ""),
                error_analysis,
                file_content,
                file_path
            )
            
            if llm_fix.get("modified_code"):
                changes = self.code_editor.apply_fix(
                    file_content,
                    llm_fix["modified_code"],
                    llm_fix.get("fix_description", "")
                )
                
                if changes["success"]:
                    with open(full_file_path, 'w', encoding='utf-8') as f:
                        f.write(changes["modified_content"])
                    
                    return {
                        "success": True,
                        "changes": changes["changes"]
                    }
            
            return {"success": False, "error": "No fix could be applied"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
