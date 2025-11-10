from openai import OpenAI
from supabase import create_client
from dotenv import load_dotenv
import os

load_dotenv()

openai_client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
supabase = create_client(
    os.getenv('SUPABASE_URL'),
    os.getenv('SUPABASE_KEY')
)

documents = [
    {
        'title': 'About Tyler King',
        'content': 'Tyler King is a software engineer and creative technologist based in Portland. He specializes in building modern web applications using TypeScript, React, SvelteKit, and Python. Tyler is passionate about solving complex technical challenges and creating intuitive user experiences.',
        'source': 'about'
    },
    {
        'title': 'Technical Skills',
        'content': 'Tyler has expertise in: Frontend development with TypeScript, React, and SvelteKit. Backend development with Python, FastAPI, and Node.js. Database technologies including PostgreSQL, Supabase, and vector databases. Cloud platforms like AWS, Netlify, and Vercel. AI/ML integration using OpenAI and LangChain.',
        'source': 'skills'
    },
    {
        'title': 'AI Chatbot Project',
        'content': 'Tyler built a custom RAG (Retrieval-Augmented Generation) chatbot for his portfolio using FastAPI, OpenAI embeddings, Supabase with pgvector, and SvelteKit. The chatbot allows visitors to ask questions about his experience and projects, with answers grounded in his actual work history.',
        'source': 'projects'
    },
    {
        'title': 'SvelteKit Portfolio',
        'content': 'Tyler created a modern portfolio website using SvelteKit, TypeScript, and Vanilla Extract CSS. The site features a responsive 2-column layout, dark/light theme switching, integration with Contentful CMS for easy content updates, and custom components for showcasing projects and blog posts.',
        'source': 'projects'
    },
    {
        'title': 'Professional Experience',
        'content': 'Tyler has experience building full-stack web applications, implementing AI-powered features, working with headless CMS platforms, and deploying scalable applications. He focuses on writing clean, maintainable code and creating excellent user experiences.',
        'source': 'experience'
    }
]

def create_embedding(text: str):
    response = openai_client.embeddings.create(
        model='text-embedding-3-small',
        input=text
    )
    return response.data[0].embedding

def seed_database():
    print('Starting to seed database...\n')

    for i, doc in enumerate(documents, 1):
        print(f'[{i}/{len(documents)}] Processing: {doc["title"]}')

        embedding = create_embedding(doc['content'])

        result = supabase.table('documents').insert({
            'title': doc['title'],
            'content': doc['content'],
            'source': doc['source'],
            'embedding': embedding,
            'metadata': {}
        }).execute()

        print(f'  Added to database\n')

    print(f'Successfully seeded {len(documents)} documents!')
    print('\nYou can now test your chatbot at http://localhost:5173')

if __name__ == '__main__':
    try:
        seed_database()
    except Exception as e:
        print(f'\nError: {e}')
        print('\nMake sure:')
        print('1. Your .env file has correct OPENAI_API_KEY, SUPABASE_URL, and SUPABASE_KEY')
        print('2. The Supabase database schema is set up (run the SQL from README.md)')
        print('3. Your virtual environment is activated')
