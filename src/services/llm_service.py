import openai
import anthropic
from typing import Dict, List, Any, Optional
from src.core.config import settings

class LLMService:
    def __init__(self):
        self.openai_client = None
        self.anthropic_client = None
        
        if settings.openai_api_key:
            openai.api_key = settings.openai_api_key
            self.openai_client = openai
        
        if settings.anthropic_api_key:
            self.anthropic_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    
    async def generate_fix_suggestion(
        self, 
        error_log: str, 
        parsed_errors: Dict[str, Any],
        file_content: Optional[str] = None,
        file_path: Optional[str] = None
    ) -> Dict[str, Any]:
        prompt = self._build_fix_prompt(error_log, parsed_errors, file_content, file_path)
        
        if self.openai_client:
            return await self._generate_with_openai(prompt)
        elif self.anthropic_client:
            return await self._generate_with_anthropic(prompt)
        else:
            raise Exception("No LLM API key configured")
    
    def _build_fix_prompt(
        self, 
        error_log: str, 
        parsed_errors: Dict[str, Any],
        file_content: Optional[str] = None,
        file_path: Optional[str] = None
    ) -> str:
        prompt = f"""
You are an expert Unity C# developer and build engineer. Analyze the following build failure and provide a fix.

ERROR LOG:
{error_log[:2000]}

PARSED ERRORS:
{parsed_errors}

"""
        
        if file_content and file_path:
            prompt += f"""
FILE TO FIX: {file_path}
FILE CONTENT:
{file_content}

"""
        
        prompt += """
Please provide:
1. Root cause analysis of the error
2. Specific fix to apply
3. Modified code (if applicable)
4. Explanation of why this fix will work
5. Any additional steps needed

Format your response as JSON with these fields:
{
    "root_cause": "Brief explanation of what went wrong",
    "fix_description": "What needs to be changed",
    "modified_code": "The corrected code (if applicable)",
    "additional_steps": ["Any other actions needed"],
    "confidence": 0.95
}
"""
        return prompt
    
    async def _generate_with_openai(self, prompt: str) -> Dict[str, Any]:
        try:
            response = await self.openai_client.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {"role": "system", "content": "You are an expert Unity C# developer specializing in build fixes."},
                    {"role": "user", "content": prompt}
                ],
                temperature=settings.llm_temperature,
                max_tokens=settings.llm_max_tokens
            )
            
            content = response.choices[0].message.content
            return self._parse_llm_response(content)
            
        except Exception as e:
            return {
                "error": f"OpenAI API error: {str(e)}",
                "root_cause": "Unable to analyze error",
                "fix_description": "Manual intervention required",
                "confidence": 0.0
            }
    
    async def _generate_with_anthropic(self, prompt: str) -> Dict[str, Any]:
        try:
            response = await self.anthropic_client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=settings.llm_max_tokens,
                temperature=settings.llm_temperature,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            content = response.content[0].text
            return self._parse_llm_response(content)
            
        except Exception as e:
            return {
                "error": f"Anthropic API error: {str(e)}",
                "root_cause": "Unable to analyze error",
                "fix_description": "Manual intervention required",
                "confidence": 0.0
            }
    
    def _parse_llm_response(self, content: str) -> Dict[str, Any]:
        try:
            import json
            if content.strip().startswith("{"):
                return json.loads(content)
            else:
                return {
                    "root_cause": "Error analysis completed",
                    "fix_description": content,
                    "confidence": 0.8
                }
        except json.JSONDecodeError:
            return {
                "root_cause": "Error analysis completed",
                "fix_description": content,
                "confidence": 0.7
            }
