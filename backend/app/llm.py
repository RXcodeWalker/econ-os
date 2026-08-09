import asyncio
import logging
from typing import Type, TypeVar, Any
from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError
from app.config import settings

logger = logging.getLogger(__name__)

# Initialize centralized NVIDIA API client
client = AsyncOpenAI(
    api_key=settings.NVIDIA_API_KEY,
    base_url="https://integrate.api.nvidia.com/v1",
    # NVIDIA Integrate occasionally accepts a request and never responds; without this
    # the SDK's 600s default stalls the whole pipeline behind one call.
    timeout=60.0,
    max_retries=0,
)

T = TypeVar("T", bound=BaseModel)

async def generate_structured_response(
    system_prompt: str,
    user_content: str,
    response_model: Type[T],
    model: str | None = None,
    temperature: float = 0.1,
    max_retries: int = 3
) -> T:
    """
    Generate a structured response from the NVIDIA LLM with retry logic.
    Handles JSON parsing errors and Pydantic validation errors.
    """
    if model is None:
        model = settings.NVIDIA_MODEL
    for attempt in range(max_retries):
        try:
            response = await client.beta.chat.completions.parse(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                response_format=response_model,
                temperature=temperature
            )
            
            parsed_result = response.choices[0].message.parsed
            if not parsed_result:
                raise ValueError("Parsed result is None")
                
            return parsed_result
            
        except (ValidationError, ValueError) as e:
            logger.warning(f"LLM Parsing error on attempt {attempt + 1}: {str(e)}")
            if attempt == max_retries - 1:
                raise e
            await asyncio.sleep(1 * (attempt + 1))
        except Exception as e:
            logger.error(f"LLM API error on attempt {attempt + 1}: {str(e)}")
            if attempt == max_retries - 1:
                raise e
            await asyncio.sleep(2 * (attempt + 1))
            
    raise RuntimeError("Failed to generate structured response after retries")
