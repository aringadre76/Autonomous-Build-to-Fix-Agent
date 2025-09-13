import git
import os
import tempfile
from typing import Dict, List, Any, Optional
from pathlib import Path

class GitService:
    def __init__(self):
        self.github_token = os.getenv("GITHUB_TOKEN")
        self.gitlab_token = os.getenv("GITLAB_TOKEN")
    
    async def clone_repository(self, repository_id: str, branch: str, target_dir: str) -> str:
        try:
            repo_url = self._get_repo_url(repository_id)
            
            repo = git.Repo.clone_from(
                repo_url,
                target_dir,
                branch=branch,
                depth=1
            )
            
            return target_dir
            
        except Exception as e:
            raise Exception(f"Failed to clone repository {repository_id}: {str(e)}")
    
    def _get_repo_url(self, repository_id: str) -> str:
        if "/" not in repository_id:
            raise Exception(f"Invalid repository ID format: {repository_id}")
        
        owner, repo_name = repository_id.split("/", 1)
        
        if self.github_token:
            return f"https://{self.github_token}@github.com/{owner}/{repo_name}.git"
        elif self.gitlab_token:
            return f"https://oauth2:{self.gitlab_token}@gitlab.com/{owner}/{repo_name}.git"
        else:
            return f"https://github.com/{owner}/{repo_name}.git"
    
    async def create_fix_branch(
        self, 
        repo_path: str, 
        branch_name: str, 
        fixes_applied: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        try:
            repo = git.Repo(repo_path)
            
            current_branch = repo.active_branch.name
            
            new_branch = repo.create_head(branch_name)
            new_branch.checkout()
            
            for fix in fixes_applied:
                file_path = fix["file"]
                if os.path.exists(file_path):
                    repo.index.add([file_path])
            
            commit_message = self._generate_commit_message(fixes_applied)
            
            repo.index.commit(commit_message)
            
            origin = repo.remote('origin')
            origin.push(new_branch)
            
            return {
                "success": True,
                "branch_name": branch_name,
                "commit_message": commit_message,
                "files_changed": [fix["file"] for fix in fixes_applied]
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _generate_commit_message(self, fixes_applied: List[Dict[str, Any]]) -> str:
        files_count = len(fixes_applied)
        
        if files_count == 1:
            file_name = os.path.basename(fixes_applied[0]["file"])
            return f"fix: resolve build failure in {file_name}"
        else:
            return f"fix: resolve build failure in {files_count} files"
    
    async def create_pull_request(
        self, 
        repository_id: str, 
        branch_name: str, 
        title: str, 
        description: str,
        base_branch: str = "main"
    ) -> Dict[str, Any]:
        try:
            import requests
            
            owner, repo_name = repository_id.split("/", 1)
            
            if self.github_token:
                return await self._create_github_pr(
                    owner, repo_name, branch_name, title, description, base_branch
                )
            elif self.gitlab_token:
                return await self._create_gitlab_mr(
                    owner, repo_name, branch_name, title, description, base_branch
                )
            else:
                return {
                    "success": False,
                    "error": "No Git token configured"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _create_github_pr(
        self, 
        owner: str, 
        repo_name: str, 
        branch_name: str, 
        title: str, 
        description: str,
        base_branch: str
    ) -> Dict[str, Any]:
        import requests
        
        url = f"https://api.github.com/repos/{owner}/{repo_name}/pulls"
        
        headers = {
            "Authorization": f"token {self.github_token}",
            "Accept": "application/vnd.github.v3+json"
        }
        
        data = {
            "title": title,
            "body": description,
            "head": branch_name,
            "base": base_branch
        }
        
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 201:
            pr_data = response.json()
            return {
                "success": True,
                "pr_number": pr_data["number"],
                "pr_url": pr_data["html_url"]
            }
        else:
            return {
                "success": False,
                "error": f"GitHub API error: {response.text}"
            }
    
    async def _create_gitlab_mr(
        self, 
        owner: str, 
        repo_name: str, 
        branch_name: str, 
        title: str, 
        description: str,
        base_branch: str
    ) -> Dict[str, Any]:
        import requests
        
        project_id = f"{owner}%2F{repo_name}"
        url = f"https://gitlab.com/api/v4/projects/{project_id}/merge_requests"
        
        headers = {
            "PRIVATE-TOKEN": self.gitlab_token
        }
        
        data = {
            "title": title,
            "description": description,
            "source_branch": branch_name,
            "target_branch": base_branch
        }
        
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 201:
            mr_data = response.json()
            return {
                "success": True,
                "pr_number": mr_data["iid"],
                "pr_url": mr_data["web_url"]
            }
        else:
            return {
                "success": False,
                "error": f"GitLab API error: {response.text}"
            }
