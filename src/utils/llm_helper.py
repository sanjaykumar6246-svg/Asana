import os
import asyncio
from typing import List, Optional
from groq import AsyncGroq
from dotenv import load_dotenv
import random
import time

load_dotenv()

class LLMHelper:
    """Helper class for LLM-based content generation using Groq."""
    
    def __init__(self, model: str = "llama-3.3-70b-versatile"):
        self.api_key = os.getenv('GROQ_API_KEY')
        if not self.api_key:
            print("Warning: GROQ_API_KEY not found in environment variables")
        self.model = model
        self.client = AsyncGroq(api_key=self.api_key)
        self.session_counter = 0
        
    def _get_session_id(self) -> str:
        """Generate unique session ID for each request."""
        self.session_counter += 1
        return f"asana-gen-{self.session_counter}-{random.randint(1000, 9999)}"
    
    async def generate_content(self, prompt: str, system_message: str = "You are a helpful assistant.", temperature: float = 0.7, timeout: int = 30) -> str:
        """Generate content using Groq LLM with timeout."""
        try:
            # Add timeout to prevent hanging
            chat_completion = await asyncio.wait_for(
                self.client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": system_message},
                        {"role": "user", "content": prompt}
                    ],
                    model=self.model,
                    temperature=temperature,
                    max_tokens=100  # Short responses for names/descriptions
                ),
                timeout=timeout
            )
            
            response = chat_completion.choices[0].message.content
            return response.strip() if response else ""
            
        except asyncio.TimeoutError:
            print(f"LLM generation timeout after {timeout}s")
            return ""
        except Exception as e:
            # Re-raise non-timeout exceptions so callers (batch logic) can detect
            # and log rate-limit or HTTP errors with full details.
            print(f"LLM generation error: {e}")
            raise
    
    async def generate_batch(self, prompts: List[str], system_message: str = "You are a helpful assistant.", batch_size: int = 5, delay: float = 12.0) -> List[str]:
        """Generate multiple content pieces in smaller batches with delays to respect rate limits.
        
        Args:
            prompts: List of prompts to process
            system_message: System message for the LLM
            batch_size: Number of prompts to process concurrently (default: 5 for Groq 30 RPM limit)
            delay: Delay in seconds between batches (default: 12.0 to stay under 30 RPM)
        
        Returns:
            List of generated content strings
        """
        results = []
        total_batches = (len(prompts) + batch_size - 1) // batch_size

        overall_start = time.time()

        for i in range(0, len(prompts), batch_size):
            batch = prompts[i:i + batch_size]
            batch_num = i // batch_size + 1

            print(f"{time.strftime('%H:%M:%S')}  Processing batch {batch_num}/{total_batches} ({len(batch)} items)... [Rate limit: 30 RPM]")

            batch_start = time.time()
            tasks = [self.generate_content(prompt, system_message) for prompt in batch]
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            batch_elapsed = time.time() - batch_start

            # Handle exceptions in batch results
            for j, result in enumerate(batch_results):
                if isinstance(result, Exception):
                    print(f"{time.strftime('%H:%M:%S')}  Error in batch item {j}: {result}")
                    results.append("")
                else:
                    results.append(result)

            print(f"{time.strftime('%H:%M:%S')}  Batch {batch_num} done (took {batch_elapsed:.2f}s). Waiting {delay}s to respect rate limit...")
            await asyncio.sleep(delay)

        overall_elapsed = time.time() - overall_start
        print(f"{time.strftime('%H:%M:%S')}  Finished processing {len(prompts)} prompts in {total_batches} batches (wall-clock {overall_elapsed:.1f}s).")

        return results
