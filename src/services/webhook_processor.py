from typing import Dict, Any
from sqlalchemy.orm import Session
from src.models.build_failure import BuildFailure
from src.services.error_parser import ErrorParser

class WebhookProcessor:
    def __init__(self):
        self.error_parser = ErrorParser()
    
    async def process_github_webhook(self, payload: Dict[str, Any], db: Session):
        if payload.get("action") != "completed":
            return {"status": "ignored", "reason": "not a completed workflow"}
        
        workflow_run = payload.get("workflow_run", {})
        if workflow_run.get("conclusion") != "failure":
            return {"status": "ignored", "reason": "workflow did not fail"}
        
        repository = payload.get("repository", {})
        head_commit = workflow_run.get("head_commit", {})
        
        build_failure = BuildFailure(
            repository_id=f"{repository.get('owner', {}).get('login')}/{repository.get('name')}",
            branch=workflow_run.get("head_branch", "main"),
            commit_sha=head_commit.get("id", ""),
            failure_type="build",
            error_log=workflow_run.get("logs_url", ""),
            parsed_errors=self.error_parser.parse_unity_errors(workflow_run.get("logs_url", ""))
        )
        
        db.add(build_failure)
        db.commit()
        db.refresh(build_failure)
        
        return {"status": "processed", "build_failure_id": build_failure.id}
    
    async def process_gitlab_webhook(self, payload: Dict[str, Any], db: Session):
        if payload.get("object_attributes", {}).get("status") != "failed":
            return {"status": "ignored", "reason": "pipeline did not fail"}
        
        project = payload.get("project", {})
        pipeline = payload.get("object_attributes", {})
        
        build_failure = BuildFailure(
            repository_id=f"{project.get('namespace')}/{project.get('name')}",
            branch=pipeline.get("ref", "main"),
            commit_sha=pipeline.get("sha", ""),
            failure_type="build",
            error_log=pipeline.get("web_url", ""),
            parsed_errors=self.error_parser.parse_unity_errors(pipeline.get("web_url", ""))
        )
        
        db.add(build_failure)
        db.commit()
        db.refresh(build_failure)
        
        return {"status": "processed", "build_failure_id": build_failure.id}
