from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from src.core.database import get_db
from src.models.build_failure import BuildFailure, FixAttempt, PullRequest
from src.services.fix_agent import FixAgent
from src.services.pr_generator import PRGenerator

dashboard_router = APIRouter()

@dashboard_router.get("/build-failures")
async def get_build_failures(
    db: Session = Depends(get_db),
    status: Optional[str] = Query(None),
    repository: Optional[str] = Query(None),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0)
):
    query = db.query(BuildFailure)
    
    if status:
        query = query.filter(BuildFailure.status == status)
    
    if repository:
        query = query.filter(BuildFailure.repository_id.contains(repository))
    
    build_failures = query.offset(offset).limit(limit).all()
    
    return {
        "build_failures": [
            {
                "id": bf.id,
                "repository": bf.repository_id,
                "branch": bf.branch,
                "commit_sha": bf.commit_sha,
                "failure_type": bf.failure_type,
                "status": bf.status,
                "created_at": bf.created_at,
                "fix_attempts_count": len(bf.fix_attempts),
                "has_pr": len(bf.fix_attempts) > 0 and any(
                    attempt.success for attempt in bf.fix_attempts
                )
            }
            for bf in build_failures
        ],
        "total": query.count(),
        "limit": limit,
        "offset": offset
    }

@dashboard_router.get("/metrics")
async def get_metrics(db: Session = Depends(get_db)):
    total_failures = db.query(BuildFailure).count()
    pending_failures = db.query(BuildFailure).filter(BuildFailure.status == "pending").count()
    fixing_failures = db.query(BuildFailure).filter(BuildFailure.status == "fixing").count()
    fixed_failures = db.query(BuildFailure).filter(BuildFailure.status == "fixed").count()
    failed_fixes = db.query(BuildFailure).filter(BuildFailure.status == "failed").count()
    
    total_attempts = db.query(FixAttempt).count()
    successful_attempts = db.query(FixAttempt).filter(FixAttempt.success == True).count()
    
    total_prs = db.query(PullRequest).count()
    merged_prs = db.query(PullRequest).filter(PullRequest.status == "merged").count()
    
    success_rate = (successful_attempts / total_attempts * 100) if total_attempts > 0 else 0
    pr_merge_rate = (merged_prs / total_prs * 100) if total_prs > 0 else 0
    
    return {
        "build_failures": {
            "total": total_failures,
            "pending": pending_failures,
            "fixing": fixing_failures,
            "fixed": fixed_failures,
            "failed": failed_fixes
        },
        "fix_attempts": {
            "total": total_attempts,
            "successful": successful_attempts,
            "success_rate": round(success_rate, 2)
        },
        "pull_requests": {
            "total": total_prs,
            "merged": merged_prs,
            "merge_rate": round(pr_merge_rate, 2)
        }
    }

@dashboard_router.get("/build-failures/{build_failure_id}")
async def get_build_failure_details(
    build_failure_id: int,
    db: Session = Depends(get_db)
):
    build_failure = db.query(BuildFailure).filter(BuildFailure.id == build_failure_id).first()
    if not build_failure:
        raise HTTPException(status_code=404, detail="Build failure not found")
    
    return {
        "id": build_failure.id,
        "repository": build_failure.repository_id,
        "branch": build_failure.branch,
        "commit_sha": build_failure.commit_sha,
        "failure_type": build_failure.failure_type,
        "error_log": build_failure.error_log,
        "parsed_errors": build_failure.parsed_errors,
        "status": build_failure.status,
        "created_at": build_failure.created_at,
        "updated_at": build_failure.updated_at,
        "fix_attempts": [
            {
                "id": attempt.id,
                "attempt_number": attempt.attempt_number,
                "fix_description": attempt.fix_description,
                "files_changed": attempt.files_changed,
                "success": attempt.success,
                "error_message": attempt.error_message,
                "created_at": attempt.created_at
            }
            for attempt in build_failure.fix_attempts
        ]
    }

@dashboard_router.post("/build-failures/{build_failure_id}/fix")
async def attempt_fix(
    build_failure_id: int,
    db: Session = Depends(get_db)
):
    fix_agent = FixAgent()
    result = await fix_agent.attempt_fix(build_failure_id, db)
    return result

@dashboard_router.post("/build-failures/{build_failure_id}/create-pr")
async def create_pull_request(
    build_failure_id: int,
    db: Session = Depends(get_db)
):
    pr_generator = PRGenerator()
    result = await pr_generator.create_pull_request(build_failure_id, db)
    return result

@dashboard_router.get("/build-failures/{build_failure_id}/pr-summary")
async def get_pr_summary(
    build_failure_id: int,
    db: Session = Depends(get_db)
):
    pr_generator = PRGenerator()
    result = await pr_generator.get_pr_summary(build_failure_id, db)
    return result
