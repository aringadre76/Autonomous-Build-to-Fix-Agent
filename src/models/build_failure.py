from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from src.core.database import Base

class BuildFailure(Base):
    __tablename__ = "build_failures"
    
    id = Column(Integer, primary_key=True, index=True)
    repository_id = Column(String, nullable=False)
    branch = Column(String, nullable=False)
    commit_sha = Column(String, nullable=False)
    failure_type = Column(String, nullable=False)  # build, test, lint, etc.
    error_log = Column(Text, nullable=False)
    parsed_errors = Column(JSON)
    status = Column(String, default="pending")  # pending, fixing, fixed, failed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    fix_attempts = relationship("FixAttempt", back_populates="build_failure")

class FixAttempt(Base):
    __tablename__ = "fix_attempts"
    
    id = Column(Integer, primary_key=True, index=True)
    build_failure_id = Column(Integer, ForeignKey("build_failures.id"))
    attempt_number = Column(Integer, nullable=False)
    fix_description = Column(Text)
    files_changed = Column(JSON)
    success = Column(Boolean, default=False)
    error_message = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    build_failure = relationship("BuildFailure", back_populates="fix_attempts")

class PullRequest(Base):
    __tablename__ = "pull_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    build_failure_id = Column(Integer, ForeignKey("build_failures.id"))
    pr_number = Column(Integer)
    pr_url = Column(String)
    title = Column(String)
    description = Column(Text)
    status = Column(String, default="open")  # open, merged, closed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    merged_at = Column(DateTime(timezone=True))
    
    build_failure = relationship("BuildFailure")
