from src.rag.retriever import Retriever
from src.rag.prompt_builder import PromptBuilder
from src.rag.llm import LLMService


class RAGPipeline:
    def __init__(self):
        self.retriever = Retriever()
        self.prompt_builder = PromptBuilder()
        self.llm = LLMService()

    def ask(self, question, top_k=6):
        chunks = self.retriever.retrieve(
            question, top_k=top_k
        )
        prompts = self.prompt_builder.build_prompt(
            question, chunks
        )

        answer = self.llm.generate_answer(prompts)

        return answer