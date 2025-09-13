from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.security import HTTPBearer
import hmac
import hashlib
import json
from typing import Dict, Any
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.models.build_failure import BuildFailure
from src.services.error_parser import ErrorParser

webhook_router = APIRouter()
security = HTTPBearer()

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

webhook_processor = WebhookProcessor()

def verify_github_signature(payload: bytes, signature: str, secret: str) -> bool:
    if not secret:
        return True
    
    expected_signature = "sha256=" + hmac.new(
        secret.encode(), payload, hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(signature, expected_signature)

@webhook_router.post("/github")
async def github_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")
    
    if not verify_github_signature(payload, signature, ""):
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    try:
        data = json.loads(payload.decode())
        result = await webhook_processor.process_github_webhook(data, db)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error processing webhook: {str(e)}")

@webhook_router.post("/gitlab")
async def gitlab_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    token = request.headers.get("X-Gitlab-Token", "")
    
    if token != "":
        raise HTTPException(status_code=401, detail="Invalid token")
    
    try:
        data = json.loads(payload.decode())
        result = await webhook_processor.process_gitlab_webhook(data, db)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error processing webhook: {str(e)}")

@webhook_router.get("/status/{build_failure_id}")
async def get_build_status(build_failure_id: int, db: Session = Depends(get_db)):
    build_failure = db.query(BuildFailure).filter(BuildFailure.id == build_failure_id).first()
    if not build_failure:
        raise HTTPException(status_code=404, detail="Build failure not found")
    
    return {
        "id": build_failure.id,
        "status": build_failure.status,
        "repository": build_failure.repository_id,
        "branch": build_failure.branch,
        "commit_sha": build_failure.commit_sha,
        "created_at": build_failure.created_at,
        "fix_attempts": len(build_failure.fix_attempts)
    }
