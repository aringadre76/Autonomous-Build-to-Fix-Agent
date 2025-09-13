from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime

from src.models.build_failure import BuildFailure, PullRequest
from src.services.git_service import GitService
from src.services.llm_service import LLMService

class PRGenerator:
    def __init__(self):
        self.git_service = GitService()
        self.llm_service = LLMService()
    
    async def create_pull_request(
        self, 
        build_failure_id: int, 
        db: Session
    ) -> Dict[str, Any]:
        try:
            build_failure = db.query(BuildFailure).filter(BuildFailure.id == build_failure_id).first()
            if not build_failure:
                return {"success": False, "error": "Build failure not found"}
            
            if build_failure.status != "fixed":
                return {"success": False, "error": "Build failure not fixed yet"}
            
            successful_attempts = [
                attempt for attempt in build_failure.fix_attempts 
                if attempt.success
            ]
            
            if not successful_attempts:
                return {"success": False, "error": "No successful fix attempts found"}
            
            latest_attempt = successful_attempts[-1]
            
            pr_title = await self._generate_pr_title(build_failure, latest_attempt)
            pr_description = await self._generate_pr_description(build_failure, latest_attempt)
            
            branch_name = f"fix/build-failure-{build_failure_id}-attempt-{latest_attempt.attempt_number}"
            
            pr_result = await self.git_service.create_pull_request(
                build_failure.repository_id,
                branch_name,
                pr_title,
                pr_description,
                build_failure.branch
            )
            
            if pr_result["success"]:
                pull_request = PullRequest(
                    build_failure_id=build_failure_id,
                    pr_number=pr_result["pr_number"],
                    pr_url=pr_result["pr_url"],
                    title=pr_title,
                    description=pr_description,
                    status="open"
                )
                
                db.add(pull_request)
                db.commit()
                db.refresh(pull_request)
                
                return {
                    "success": True,
                    "pr_number": pr_result["pr_number"],
                    "pr_url": pr_result["pr_url"],
                    "pull_request_id": pull_request.id
                }
            else:
                return {
                    "success": False,
                    "error": pr_result.get("error", "Failed to create pull request")
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _generate_pr_title(self, build_failure: BuildFailure, fix_attempt) -> str:
        try:
            prompt = f"""
Generate a concise, professional pull request title for a build fix.

Build Failure Details:
- Repository: {build_failure.repository_id}
- Branch: {build_failure.branch}
- Failure Type: {build_failure.failure_type}
- Fix Description: {fix_attempt.fix_description}

Generate a title that:
1. Is under 50 characters
2. Starts with "fix:" or "build:"
3. Clearly describes what was fixed
4. Is professional and clear

Return only the title, no additional text.
"""
            
            response = await self.llm_service.generate_fix_suggestion(prompt, {})
            title = response.get("fix_description", "").strip()
            
            if not title or len(title) > 50:
                return f"fix: resolve {build_failure.failure_type} failure"
            
            return title
            
        except Exception:
            return f"fix: resolve {build_failure.failure_type} failure"
    
    async def _generate_pr_description(self, build_failure: BuildFailure, fix_attempt) -> str:
        try:
            prompt = f"""
Generate a comprehensive pull request description for an automated build fix.

Build Failure Details:
- Repository: {build_failure.repository_id}
- Branch: {build_failure.branch}
- Commit SHA: {build_failure.commit_sha}
- Failure Type: {build_failure.failure_type}
- Error Log: {build_failure.error_log[:500]}...

Fix Details:
- Fix Description: {fix_attempt.fix_description}
- Files Changed: {fix_attempt.files_changed}
- Attempt Number: {fix_attempt.attempt_number}

Generate a description that includes:
1. Summary of the issue
2. Root cause analysis
3. What was changed
4. How the fix works
5. Testing performed
6. Any additional notes

Format as markdown with clear sections.
"""
            
            response = await self.llm_service.generate_fix_suggestion(prompt, {})
            description = response.get("fix_description", "")
            
            if not description:
                description = self._generate_fallback_description(build_failure, fix_attempt)
            
            return description
            
        except Exception:
            return self._generate_fallback_description(build_failure, fix_attempt)
    
    def _generate_fallback_description(self, build_failure: BuildFailure, fix_attempt) -> str:
        return f"""## Build Fix Summary

This PR automatically fixes a {build_failure.failure_type} failure in the {build_failure.repository_id} repository.

### Issue Details
- **Repository**: {build_failure.repository_id}
- **Branch**: {build_failure.branch}
- **Commit**: {build_failure.commit_sha}
- **Failure Type**: {build_failure.failure_type}

### Fix Applied
{fix_attempt.fix_description}

### Files Changed
{', '.join(fix_attempt.files_changed) if fix_attempt.files_changed else 'No files changed'}

### Validation
- Fix applied successfully
- Build validation completed
- Ready for review

---
*This PR was automatically generated by the Build-to-Fix Agent*"""
    
    async def update_pr_status(self, pr_id: int, status: str, db: Session) -> Dict[str, Any]:
        try:
            pull_request = db.query(PullRequest).filter(PullRequest.id == pr_id).first()
            if not pull_request:
                return {"success": False, "error": "Pull request not found"}
            
            pull_request.status = status
            
            if status == "merged":
                pull_request.merged_at = datetime.utcnow()
            
            db.commit()
            
            return {"success": True, "status": status}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def get_pr_summary(self, build_failure_id: int, db: Session) -> Dict[str, Any]:
        try:
            build_failure = db.query(BuildFailure).filter(BuildFailure.id == build_failure_id).first()
            if not build_failure:
                return {"success": False, "error": "Build failure not found"}
            
            pull_requests = db.query(PullRequest).filter(
                PullRequest.build_failure_id == build_failure_id
            ).all()
            
            return {
                "success": True,
                "build_failure_id": build_failure_id,
                "repository": build_failure.repository_id,
                "branch": build_failure.branch,
                "status": build_failure.status,
                "pull_requests": [
                    {
                        "id": pr.id,
                        "pr_number": pr.pr_number,
                        "pr_url": pr.pr_url,
                        "title": pr.title,
                        "status": pr.status,
                        "created_at": pr.created_at,
                        "merged_at": pr.merged_at
                    }
                    for pr in pull_requests
                ]
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
