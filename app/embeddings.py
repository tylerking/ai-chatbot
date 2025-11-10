from openai import OpenAI
from app.config import settings
from app.supabase_client import supabase_client
from typing import List, Dict


class RAGEngine:
    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)

    def create_embedding(self, text: str) -> List[float]:
        response = self.client.embeddings.create(
            model=settings.embedding_model,
            input=text
        )
        return response.data[0].embedding

    def retrieve_context(self, question: str, limit: int = 5) -> List[Dict]:
        query_embedding = self.create_embedding(question)
        similar_docs = supabase_client.search_similar(query_embedding, limit)
        return similar_docs

    def generate_answer(self, question: str, context: List[Dict]) -> str:
        context_text = '\n\n'.join([
            f"Source: {doc.get('source', 'Unknown')}\n{doc.get('content', '')}"
            for doc in context
        ])

        system_prompt = """You are Tyler King's AI assistant. Answer questions about Tyler's experience, projects, and skills based on the provided context.

Guidelines:
- Be conversational and friendly
- Only use information from the provided context
- If you don't know something, say so honestly
- Keep answers concise (2-3 sentences max)
- Speak in first person as if you're Tyler's representative"""

        user_prompt = f"""Context about Tyler:
{context_text}

Question: {question}

Answer based on the context above:"""

        response = self.client.chat.completions.create(
            model=settings.chat_model,
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt}
            ],
            temperature=settings.temperature,
            max_tokens=settings.max_tokens
        )

        return response.choices[0].message.content

    def answer_question(self, question: str) -> Dict:
        context = self.retrieve_context(question)

        if not context:
            return {
                'answer': "I don't have enough information to answer that question. Try asking about Tyler's projects, experience, or technical skills.",
                'sources': []
            }

        answer = self.generate_answer(question, context)

        sources = [
            {
                'title': doc.get('title', 'Unknown'),
                'source': doc.get('source', 'Unknown')
            }
            for doc in context[:3]
        ]

        return {
            'answer': answer,
            'sources': sources
        }


rag_engine = RAGEngine()
