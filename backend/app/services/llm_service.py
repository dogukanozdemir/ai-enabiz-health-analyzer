from typing import List, Dict, Optional, Literal
from openai import AsyncOpenAI
from anthropic import AsyncAnthropic
from app.config import settings
import json


class LLMService:
    """Unified interface for LLM providers (OpenAI and Anthropic)"""
    
    def __init__(self, provider: Optional[str] = None):
        """
        Initialize LLM service
        
        Args:
            provider: "openai" or "anthropic". If None, uses settings.llm_provider
        """
        self.provider = provider or settings.llm_provider
        
        if self.provider == "openai":
            self.client = AsyncOpenAI(api_key=settings.openai_api_key)
            self.model = "gpt-4-turbo-preview"
        elif self.provider == "anthropic":
            self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)
            self.model = "claude-sonnet-4-5-20250929"
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")
    
    async def categorize_tests(self, test_names: List[str]) -> Dict[str, str]:
        """
        Categorize blood tests into logical groups
        
        Args:
            test_names: List of test names to categorize
            
        Returns:
            Dictionary mapping test names to category names
        """
        prompt = f"""You are a medical expert helping to categorize blood tests into logical groups.

Given the following list of blood test names, group them into meaningful medical categories.

Test Names:
{json.dumps(test_names, indent=2, ensure_ascii=False)}

Guidelines:
1. Common categories include: Complete Blood Count (CBC), Thyroid Panel, Liver Function, Kidney Function, Lipid Panel, Vitamins & Minerals, Metabolic Panel, Hormones, Immunology, etc.
2. Create new categories if needed for tests that don't fit standard groups
3. Be consistent with naming (use English names)
4. Return ONLY a valid JSON object mapping each test name to its category

Example format:
{{
  "WBC": "Complete Blood Count",
  "TSH": "Thyroid Panel",
  "ALT": "Liver Function"
}}

Return only the JSON object, no additional text."""

        if self.provider == "openai":
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a medical expert assistant that returns only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            result = response.choices[0].message.content
        else:  # anthropic
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                temperature=0.3,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            result = response.content[0].text
        
        # Parse JSON response
        try:
            categorization = json.loads(result)
            return categorization
        except json.JSONDecodeError:
            # Try to extract JSON from response
            import re
            json_match = re.search(r'\{.*\}', result, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            raise ValueError("Failed to parse LLM response as JSON")
    
    async def analyze_health_trends(self, health_data: Dict) -> str:
        """
        Analyze health trends and provide insights in structured format
        
        Args:
            health_data: Dictionary containing test results, trends, etc.
            
        Returns:
            Analysis text with insights and recommendations in markdown
        """
        prompt = f"""You are a medical AI assistant analyzing a patient's health data over time.

Health Data:
{json.dumps(health_data, indent=2, ensure_ascii=False)}

Analyze the patient's health data and provide a structured report with these sections:

## EXECUTIVE SUMMARY
Brief 2-3 sentence overview of overall health status.

## KEY FINDINGS
- List 3-5 most important observations
- Include specific test values and dates

## ABNORMAL RESULTS
- Tests outside reference ranges
- Severity assessment (mild/moderate/severe)
- Potential implications

## TRENDS OVER TIME
- Compare recent vs historical values
- Improving, stable, or declining trends

## RECOMMENDATIONS
1. Numbered list of actionable recommendations
2. Tests to monitor
3. When to consult doctor

Format response in clean markdown with proper headings.
Remember: This is for informational purposes only and not a substitute for professional medical advice."""

        if self.provider == "openai":
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a knowledgeable medical AI assistant helping patients understand their health data."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5
            )
            return response.choices[0].message.content
        else:  # anthropic
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                temperature=0.5,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            return response.content[0].text
    
    async def analyze_single_test_trend(self, test_name: str, history: List[Dict]) -> str:
        """
        Analyze trend for a single test over time
        
        Args:
            test_name: Name of the test
            history: List of test results with dates and values
            
        Returns:
            Analysis of the trend
        """
        prompt = f"""Analyze the trend for the following blood test over time:

Test: {test_name}

History:
{json.dumps(history, indent=2, ensure_ascii=False)}

Provide:
1. Overall trend (increasing, decreasing, stable, fluctuating)
2. Whether values are generally within normal range
3. Any concerning patterns
4. Brief explanation of what this test measures

Keep the response concise and patient-friendly."""

        if self.provider == "openai":
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a medical AI explaining blood test trends to patients."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5
            )
            return response.choices[0].message.content
        else:  # anthropic
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                temperature=0.5,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            return response.content[0].text
    
    async def get_test_explanation(self, test_name: str, result: Dict) -> str:
        """
        Get explanation for a specific test result
        
        Args:
            test_name: Name of the test
            result: Test result data
            
        Returns:
            Explanation of what the test measures and what the result means
        """
        prompt = f"""Explain the following blood test result to a patient:

Test: {test_name}
Result: {result.get('value')} {result.get('unit')}
Reference Range: {result.get('reference_range')}
Status: {result.get('status')}

Provide:
1. What this test measures
2. What the result means
3. Whether it's normal or concerning (in simple terms)

Keep it brief and patient-friendly."""

        if self.provider == "openai":
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful medical AI explaining test results to patients."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=500
            )
            return response.choices[0].message.content
        else:  # anthropic
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=500,
                temperature=0.5,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            return response.content[0].text
    
    async def chat_completion(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        General chat completion with conversation history
        
        Args:
            system_prompt: System prompt with context
            messages: List of {"role": "user/assistant", "content": "..."}
            temperature: Response randomness (0-1)
            max_tokens: Maximum response length
            
        Returns:
            AI response text
        """
        if self.provider == "openai":
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt}
                ] + messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            return response.choices[0].message.content
        else:  # anthropic
            # Claude doesn't use system role in messages, uses system parameter
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_prompt,
                messages=messages
            )
            return response.content[0].text

