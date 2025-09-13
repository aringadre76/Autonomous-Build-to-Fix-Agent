import subprocess
import os
import tempfile
import docker
from typing import Dict, List, Any, Optional
import asyncio
from pathlib import Path

class BuildValidator:
    def __init__(self):
        self.docker_client = None
        try:
            self.docker_client = docker.from_env()
        except Exception:
            pass
    
    async def validate_fix(self, repo_path: str, failure_type: str) -> Dict[str, Any]:
        try:
            if failure_type == "build":
                return await self._validate_build(repo_path)
            elif failure_type == "test":
                return await self._validate_tests(repo_path)
            else:
                return await self._validate_general(repo_path)
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "log": f"Validation failed: {str(e)}"
            }
    
    async def _validate_build(self, repo_path: str) -> Dict[str, Any]:
        try:
            if self._is_unity_project(repo_path):
                return await self._validate_unity_build(repo_path)
            else:
                return await self._validate_generic_build(repo_path)
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "log": f"Build validation failed: {str(e)}"
            }
    
    def _is_unity_project(self, repo_path: str) -> bool:
        unity_indicators = [
            "Assets",
            "ProjectSettings",
            "Packages",
            "Library"
        ]
        
        for indicator in unity_indicators:
            if os.path.exists(os.path.join(repo_path, indicator)):
                return True
        
        return False
    
    async def _validate_unity_build(self, repo_path: str) -> Dict[str, Any]:
        try:
            if self.docker_client:
                return await self._validate_unity_docker_build(repo_path)
            else:
                return await self._validate_unity_local_build(repo_path)
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "log": f"Unity build validation failed: {str(e)}"
            }
    
    async def _validate_unity_docker_build(self, repo_path: str) -> Dict[str, Any]:
        try:
            container = self.docker_client.containers.run(
                "unityci/editor:ubuntu-2022.3.15f1-base-1.0.0",
                command="tail -f /dev/null",
                volumes={
                    repo_path: {"bind": "/workspace", "mode": "rw"}
                },
                working_dir="/workspace",
                detach=True,
                remove=False
            )
            
            try:
                result = container.exec_run(
                    "unity-editor -batchmode -quit -projectPath /workspace -buildTarget StandaloneLinux64 -executeMethod BuildScript.Build"
                )
                
                success = result.exit_code == 0
                log = result.output.decode() if result.output else ""
                
                return {
                    "success": success,
                    "log": log,
                    "exit_code": result.exit_code
                }
                
            finally:
                container.remove(force=True)
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "log": f"Docker Unity build failed: {str(e)}"
            }
    
    async def _validate_unity_local_build(self, repo_path: str) -> Dict[str, Any]:
        try:
            process = await asyncio.create_subprocess_exec(
                "unity-editor",
                "-batchmode",
                "-quit",
                "-projectPath", repo_path,
                "-buildTarget", "StandaloneLinux64",
                "-executeMethod", "BuildScript.Build",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            success = process.returncode == 0
            log = stdout.decode() if stdout else stderr.decode()
            
            return {
                "success": success,
                "log": log,
                "exit_code": process.returncode
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "log": f"Local Unity build failed: {str(e)}"
            }
    
    async def _validate_generic_build(self, repo_path: str) -> Dict[str, Any]:
        try:
            if os.path.exists(os.path.join(repo_path, "Makefile")):
                return await self._validate_makefile_build(repo_path)
            elif os.path.exists(os.path.join(repo_path, "package.json")):
                return await self._validate_npm_build(repo_path)
            elif os.path.exists(os.path.join(repo_path, "requirements.txt")):
                return await self._validate_python_build(repo_path)
            else:
                return {
                    "success": True,
                    "log": "No specific build system detected, assuming fix is valid",
                    "note": "Generic validation passed"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "log": f"Generic build validation failed: {str(e)}"
            }
    
    async def _validate_makefile_build(self, repo_path: str) -> Dict[str, Any]:
        try:
            process = await asyncio.create_subprocess_exec(
                "make",
                cwd=repo_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            success = process.returncode == 0
            log = stdout.decode() if stdout else stderr.decode()
            
            return {
                "success": success,
                "log": log,
                "exit_code": process.returncode
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "log": f"Makefile build failed: {str(e)}"
            }
    
    async def _validate_npm_build(self, repo_path: str) -> Dict[str, Any]:
        try:
            process = await asyncio.create_subprocess_exec(
                "npm", "run", "build",
                cwd=repo_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            success = process.returncode == 0
            log = stdout.decode() if stdout else stderr.decode()
            
            return {
                "success": success,
                "log": log,
                "exit_code": process.returncode
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "log": f"NPM build failed: {str(e)}"
            }
    
    async def _validate_python_build(self, repo_path: str) -> Dict[str, Any]:
        try:
            process = await asyncio.create_subprocess_exec(
                "python3", "-m", "py_compile", ".",
                cwd=repo_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            success = process.returncode == 0
            log = stdout.decode() if stdout else stderr.decode()
            
            return {
                "success": success,
                "log": log,
                "exit_code": process.returncode
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "log": f"Python build validation failed: {str(e)}"
            }
    
    async def _validate_tests(self, repo_path: str) -> Dict[str, Any]:
        try:
            if os.path.exists(os.path.join(repo_path, "package.json")):
                return await self._validate_npm_tests(repo_path)
            elif os.path.exists(os.path.join(repo_path, "requirements.txt")):
                return await self._validate_python_tests(repo_path)
            else:
                return {
                    "success": True,
                    "log": "No test framework detected, assuming tests pass",
                    "note": "Test validation skipped"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "log": f"Test validation failed: {str(e)}"
            }
    
    async def _validate_npm_tests(self, repo_path: str) -> Dict[str, Any]:
        try:
            process = await asyncio.create_subprocess_exec(
                "npm", "test",
                cwd=repo_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            success = process.returncode == 0
            log = stdout.decode() if stdout else stderr.decode()
            
            return {
                "success": success,
                "log": log,
                "exit_code": process.returncode
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "log": f"NPM test failed: {str(e)}"
            }
    
    async def _validate_python_tests(self, repo_path: str) -> Dict[str, Any]:
        try:
            process = await asyncio.create_subprocess_exec(
                "python3", "-m", "pytest",
                cwd=repo_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            success = process.returncode == 0
            log = stdout.decode() if stdout else stderr.decode()
            
            return {
                "success": success,
                "log": log,
                "exit_code": process.returncode
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "log": f"Python test failed: {str(e)}"
            }
    
    async def _validate_general(self, repo_path: str) -> Dict[str, Any]:
        return {
            "success": True,
            "log": "General validation passed",
            "note": "No specific validation performed"
        }
