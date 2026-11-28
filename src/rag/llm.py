from groq import Groq
from src.config import settings


class LLMService:

    def __init__(self):
        self.client = Groq( api_key=settings.groq_api_key)
        self.model = settings.groq_model

    def generate_answer(self, prompts):
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": prompts["system_prompt"]
                },
                {
                    "role": "user",
                    "content": prompts["user_prompt"]
                }
            ],
            temperature=0.2,
            max_completion_tokens=1500
        )

        return response.choices[0].message.content