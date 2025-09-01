"""
AI service for generating outlines and slide content using LLM providers
"""
import asyncio
import json
import logging
import re
from typing import Dict, List, Optional, Any, Union
from uuid import uuid4

import openai
import google.generativeai as genai
import tiktoken

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError, ProcessingError, ValidationError

logger = logging.getLogger(__name__)
settings = get_settings()


class AIService:
    """Service for AI-powered content generation"""
    
    def __init__(self):
        self.openai_client = None
        self.gemini_model = None
        
        # Initialize OpenAI
        if settings.OPENAI_API_KEY:
            openai.api_key = settings.OPENAI_API_KEY
            self.openai_client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            logger.info("Initialized OpenAI client")
        
        # Initialize Google Gemini
        if settings.GOOGLE_AI_API_KEY:
            genai.configure(api_key=settings.GOOGLE_AI_API_KEY)
            self.gemini_model = genai.GenerativeModel('gemini-pro')
            logger.info("Initialized Google Gemini client")
        
        if not self.openai_client and not self.gemini_model:
            logger.warning("No AI providers configured")
    
    async def generate_outline(
        self,
        source_content: str,
        source_type: str = "topic",
        audience: Optional[str] = None,
        tone: Optional[str] = None,
        slide_count: Optional[int] = None,
        language: str = "en"
    ) -> Dict[str, Any]:
        """Generate presentation outline from content"""
        
        try:
            # Prepare prompt
            prompt = self._build_outline_prompt(
                source_content, source_type, audience, tone, slide_count, language
            )
            
            # Generate with primary provider
            if self.openai_client:
                result = await self._generate_outline_openai(prompt)
            elif self.gemini_model:
                result = await self._generate_outline_gemini(prompt)
            else:
                raise ExternalServiceError("AI Provider", "No AI providers available")
            
            # Validate and structure result
            outline = self._parse_outline_response(result, source_content, source_type)
            
            return outline
            
        except Exception as e:
            logger.error(f"Outline generation failed: {e}", exc_info=True)
            if isinstance(e, (ExternalServiceError, ProcessingError, ValidationError)):
                raise
            raise ProcessingError(f"AI outline generation failed: {str(e)}")
    
    async def generate_slide_content(
        self,
        outline_node: Dict[str, Any],
        context: Dict[str, Any],
        slide_index: int
    ) -> Dict[str, Any]:
        """Generate detailed slide content from outline node"""
        
        try:
            prompt = self._build_slide_content_prompt(outline_node, context, slide_index)
            
            if self.openai_client:
                result = await self._generate_content_openai(prompt)
            elif self.gemini_model:
                result = await self._generate_content_gemini(prompt)
            else:
                raise ExternalServiceError("AI Provider", "No AI providers available")
            
            slide_content = self._parse_slide_content_response(result, outline_node)
            
            return slide_content
            
        except Exception as e:
            logger.error(f"Slide content generation failed: {e}", exc_info=True)
            if isinstance(e, (ExternalServiceError, ProcessingError, ValidationError)):
                raise
            raise ProcessingError(f"AI slide generation failed: {str(e)}")
    
    async def rewrite_content(
        self,
        original_content: str,
        instruction: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Rewrite content based on instruction"""
        
        try:
            prompt = self._build_rewrite_prompt(original_content, instruction, context)
            
            if self.openai_client:
                result = await self._generate_content_openai(prompt, max_tokens=500)
            elif self.gemini_model:
                result = await self._generate_content_gemini(prompt)
            else:
                raise ExternalServiceError("AI Provider", "No AI providers available")
            
            return result.strip()
            
        except Exception as e:
            logger.error(f"Content rewriting failed: {e}", exc_info=True)
            if isinstance(e, (ExternalServiceError, ProcessingError, ValidationError)):
                raise
            raise ProcessingError(f"AI rewriting failed: {str(e)}")
    
    def _build_outline_prompt(
        self,
        content: str,
        source_type: str,
        audience: Optional[str],
        tone: Optional[str],
        slide_count: Optional[int],
        language: str
    ) -> str:
        \"\"\"Build prompt for outline generation\"\"\"\n        \n        # Limit content length to prevent token overflow\n        max_content_length = 4000  # Leave room for prompt structure\n        if len(content) > max_content_length:\n            content = content[:max_content_length] + \"...[truncated]\"\n        \n        audience_text = f\" for {audience}\" if audience else \"\"\n        tone_text = f\" with a {tone} tone\" if tone else \"\"\n        slide_limit = slide_count or 20\n        \n        prompt = f\"\"\"Create a presentation outline{audience_text}{tone_text} based on the following {source_type}.\n\nContent:\n{content}\n\nRequirements:\n- Maximum {slide_limit} slides\n- Language: {language}\n- Include a compelling title\n- Create logical sections with subsections\n- Each slide should have a clear purpose\n- Include speaker notes suggestions\n- Suggest relevant images or visuals\n\nPlease respond with a JSON structure containing:\n{{\n  \"title\": \"Presentation title\",\n  \"audience\": \"{audience or 'General'}\",\n  \"tone\": \"{tone or 'professional'}\",\n  \"language\": \"{language}\",\n  \"estimatedSlideCount\": number,\n  \"nodes\": [\n    {{\n      \"id\": \"unique_id\",\n      \"title\": \"Slide title\",\n      \"content\": \"Main content or bullet points\",\n      \"type\": \"slide\",\n      \"level\": 0,\n      \"index\": 0,\n      \"speakerNotes\": \"Notes for presenter\",\n      \"imagePrompt\": \"Description of relevant image\",\n      \"estimatedDuration\": 2,\n      \"children\": []\n    }}\n  ]\n}}\n\nEnsure the JSON is valid and complete.\"\"\"\n        \n        return prompt\n    \n    def _build_slide_content_prompt(\n        self,\n        outline_node: Dict[str, Any],\n        context: Dict[str, Any],\n        slide_index: int\n    ) -> str:\n        \"\"\"Build prompt for detailed slide content generation\"\"\"\n        \n        title = outline_node.get(\"title\", \"Slide\")\n        content = outline_node.get(\"content\", \"\")\n        speaker_notes = outline_node.get(\"speakerNotes\", \"\")\n        \n        audience = context.get(\"audience\", \"general audience\")\n        tone = context.get(\"tone\", \"professional\")\n        \n        prompt = f\"\"\"Generate detailed content for slide #{slide_index + 1} with title \"{title}\".\n\nCurrent outline content:\n{content}\n\nContext:\n- Audience: {audience}\n- Tone: {tone}\n- This is slide {slide_index + 1} in the presentation\n\nPlease expand this into:\n1. A refined slide title (if needed)\n2. 3-5 clear bullet points or main content blocks\n3. Detailed speaker notes\n4. Suggestions for visuals or charts\n\nRespond in JSON format:\n{{\n  \"title\": \"Final slide title\",\n  \"bullets\": [\"Point 1\", \"Point 2\", \"Point 3\"],\n  \"speakerNotes\": \"Detailed notes for the presenter\",\n  \"visualSuggestions\": [\"Suggested chart or image\"],\n  \"estimatedDuration\": 2\n}}\"\"\"\n        \n        return prompt\n    \n    def _build_rewrite_prompt(\n        self,\n        original_content: str,\n        instruction: str,\n        context: Optional[Dict[str, Any]]\n    ) -> str:\n        \"\"\"Build prompt for content rewriting\"\"\"\n        \n        context_text = \"\"\n        if context:\n            audience = context.get(\"audience\")\n            tone = context.get(\"tone\")\n            if audience:\n                context_text += f\"\\nAudience: {audience}\"\n            if tone:\n                context_text += f\"\\nTone: {tone}\"\n        \n        prompt = f\"\"\"Rewrite the following content based on the instruction provided.\n\nOriginal content:\n{original_content}\n\nInstruction: {instruction}{context_text}\n\nProvide only the rewritten content, maintaining the same structure and format:\"\"\"\n        \n        return prompt\n    \n    async def _generate_outline_openai(self, prompt: str) -> str:\n        \"\"\"Generate outline using OpenAI\"\"\"\n        try:\n            response = await self.openai_client.chat.completions.create(\n                model=\"gpt-4\",\n                messages=[\n                    {\n                        \"role\": \"system\",\n                        \"content\": \"You are an expert presentation designer. Create well-structured, engaging presentation outlines in valid JSON format.\"\n                    },\n                    {\n                        \"role\": \"user\",\n                        \"content\": prompt\n                    }\n                ],\n                max_tokens=2000,\n                temperature=0.7\n            )\n            \n            return response.choices[0].message.content\n            \n        except Exception as e:\n            raise ExternalServiceError(\"OpenAI\", f\"API call failed: {str(e)}\")\n    \n    async def _generate_outline_gemini(self, prompt: str) -> str:\n        \"\"\"Generate outline using Google Gemini\"\"\"\n        try:\n            # Run in thread pool since Gemini client is synchronous\n            loop = asyncio.get_event_loop()\n            response = await loop.run_in_executor(\n                None,\n                lambda: self.gemini_model.generate_content(prompt)\n            )\n            \n            return response.text\n            \n        except Exception as e:\n            raise ExternalServiceError(\"Google Gemini\", f\"API call failed: {str(e)}\")\n    \n    async def _generate_content_openai(self, prompt: str, max_tokens: int = 1000) -> str:\n        \"\"\"Generate content using OpenAI\"\"\"\n        try:\n            response = await self.openai_client.chat.completions.create(\n                model=\"gpt-4\",\n                messages=[\n                    {\n                        \"role\": \"system\",\n                        \"content\": \"You are an expert content writer. Create clear, engaging presentation content.\"\n                    },\n                    {\n                        \"role\": \"user\",\n                        \"content\": prompt\n                    }\n                ],\n                max_tokens=max_tokens,\n                temperature=0.7\n            )\n            \n            return response.choices[0].message.content\n            \n        except Exception as e:\n            raise ExternalServiceError(\"OpenAI\", f\"API call failed: {str(e)}\")\n    \n    async def _generate_content_gemini(self, prompt: str) -> str:\n        \"\"\"Generate content using Google Gemini\"\"\"\n        try:\n            loop = asyncio.get_event_loop()\n            response = await loop.run_in_executor(\n                None,\n                lambda: self.gemini_model.generate_content(prompt)\n            )\n            \n            return response.text\n            \n        except Exception as e:\n            raise ExternalServiceError(\"Google Gemini\", f\"API call failed: {str(e)}\")\n    \n    def _parse_outline_response(self, response: str, source_content: str, source_type: str) -> Dict[str, Any]:\n        \"\"\"Parse and validate outline response\"\"\"\n        try:\n            # Extract JSON from response (handle markdown code blocks)\n            json_match = re.search(r'```(?:json)?\\s*({.*?})\\s*```', response, re.DOTALL)\n            if json_match:\n                json_str = json_match.group(1)\n            else:\n                # Try to find JSON without code blocks\n                json_str = response.strip()\n                if not json_str.startswith('{'):\n                    # Look for JSON-like content\n                    lines = json_str.split('\\n')\n                    json_lines = []\n                    in_json = False\n                    for line in lines:\n                        if line.strip().startswith('{'):\n                            in_json = True\n                        if in_json:\n                            json_lines.append(line)\n                        if line.strip().endswith('}') and in_json:\n                            break\n                    json_str = '\\n'.join(json_lines)\n            \n            outline_data = json.loads(json_str)\n            \n            # Validate required fields\n            required_fields = ['title', 'nodes']\n            for field in required_fields:\n                if field not in outline_data:\n                    raise ValidationError(f\"Missing required field: {field}\")\n            \n            # Add metadata\n            outline_data['id'] = str(uuid4())\n            outline_data['sourceType'] = source_type\n            outline_data['generatedAt'] = None  # Will be set by caller\n            \n            # Ensure nodes have proper structure\n            for i, node in enumerate(outline_data['nodes']):\n                if 'id' not in node:\n                    node['id'] = str(uuid4())\n                if 'index' not in node:\n                    node['index'] = i\n                if 'type' not in node:\n                    node['type'] = 'slide'\n                if 'level' not in node:\n                    node['level'] = 0\n            \n            return outline_data\n            \n        except json.JSONDecodeError as e:\n            logger.error(f\"Failed to parse outline JSON: {e}\")\n            logger.error(f\"Response was: {response}\")\n            raise ProcessingError(\"AI generated invalid JSON response\")\n        except Exception as e:\n            logger.error(f\"Outline parsing failed: {e}\")\n            raise ProcessingError(f\"Failed to parse outline: {str(e)}\")\n    \n    def _parse_slide_content_response(self, response: str, outline_node: Dict[str, Any]) -> Dict[str, Any]:\n        \"\"\"Parse and validate slide content response\"\"\"\n        try:\n            # Extract JSON from response\n            json_match = re.search(r'```(?:json)?\\s*({.*?})\\s*```', response, re.DOTALL)\n            if json_match:\n                json_str = json_match.group(1)\n            else:\n                json_str = response.strip()\n            \n            content_data = json.loads(json_str)\n            \n            # Ensure required fields with fallbacks\n            slide_content = {\n                'title': content_data.get('title', outline_node.get('title', 'Untitled Slide')),\n                'bullets': content_data.get('bullets', [outline_node.get('content', '')]),\n                'speakerNotes': content_data.get('speakerNotes', outline_node.get('speakerNotes', '')),\n                'visualSuggestions': content_data.get('visualSuggestions', []),\n                'estimatedDuration': content_data.get('estimatedDuration', 2)\n            }\n            \n            return slide_content\n            \n        except json.JSONDecodeError:\n            # Fallback to plain text parsing\n            logger.warning(\"Failed to parse slide content as JSON, using fallback\")\n            return {\n                'title': outline_node.get('title', 'Untitled Slide'),\n                'bullets': [response.strip()],\n                'speakerNotes': '',\n                'visualSuggestions': [],\n                'estimatedDuration': 2\n            }\n    \n    def count_tokens(self, text: str, model: str = \"gpt-4\") -> int:\n        \"\"\"Count tokens in text for the given model\"\"\"\n        try:\n            encoding = tiktoken.encoding_for_model(model)\n            return len(encoding.encode(text))\n        except Exception:\n            # Fallback estimation: roughly 4 characters per token\n            return len(text) // 4\n    \n    def estimate_cost(self, input_tokens: int, output_tokens: int, model: str = \"gpt-4\") -> float:\n        \"\"\"Estimate API cost in USD\"\"\"\n        # Rough pricing (as of 2024) - should be updated with current rates\n        pricing = {\n            \"gpt-4\": {\"input\": 0.03 / 1000, \"output\": 0.06 / 1000},\n            \"gpt-3.5-turbo\": {\"input\": 0.001 / 1000, \"output\": 0.002 / 1000},\n            \"gemini-pro\": {\"input\": 0.0005 / 1000, \"output\": 0.0015 / 1000}\n        }\n        \n        rates = pricing.get(model, pricing[\"gpt-4\"])\n        return (input_tokens * rates[\"input\"]) + (output_tokens * rates[\"output\"])