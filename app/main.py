from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.config import settings
from app.embeddings import rag_engine


limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title='Tyler King AI Chatbot API')

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)


class QuestionRequest(BaseModel):
    question: str


class QuestionResponse(BaseModel):
    answer: str
    sources: list[dict]


@app.get('/')
async def root():
    return {
        'service': 'AI Chatbot',
        'status': 'running',
        'version': '1.0.0'
    }


@app.get('/health')
async def health_check():
    return {'status': 'healthy'}


@app.post('/qa', response_model=QuestionResponse)
@limiter.limit(f'{settings.rate_limit_per_minute}/minute')
async def ask_question(request: Request, question_req: QuestionRequest):
    if not question_req.question or len(question_req.question.strip()) < 3:
        raise HTTPException(
            status_code=400,
            detail='Question must be at least 3 characters'
        )

    try:
        result = rag_engine.answer_question(question_req.question)
        return QuestionResponse(
            answer=result['answer'],
            sources=result['sources']
        )
    except Exception as e:
        print(f'Error processing question: {e}')
        raise HTTPException(
            status_code=500,
            detail='Error processing your question'
        )


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)
