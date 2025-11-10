import requests
from openai import OpenAI
from supabase import create_client
from dotenv import load_dotenv
import os
from typing import List, Dict

load_dotenv()

openai_client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
supabase = create_client(
    os.getenv('SUPABASE_URL'),
    os.getenv('SUPABASE_KEY')
)

SANITY_PROJECT_ID = os.getenv('SANITY_PROJECT_ID')
SANITY_DATASET = os.getenv('SANITY_DATASET', 'production')
SANITY_API_VERSION = '2024-01-01'


def portable_text_to_plain_text(blocks: List[Dict]) -> str:
    if not blocks or not isinstance(blocks, list):
        return ''

    text_parts = []
    for block in blocks:
        if block.get('_type') == 'block' and 'children' in block:
            for child in block['children']:
                if 'text' in child:
                    text_parts.append(child['text'])

    return ' '.join(text_parts).strip()


def fetch_sanity_content(query: str) -> List[Dict]:
    url = f'https://{SANITY_PROJECT_ID}.api.sanity.io/v{SANITY_API_VERSION}/data/query/{SANITY_DATASET}'
    params = {'query': query}
    response = requests.get(url, params=params)
    response.raise_for_status()
    return response.json().get('result', [])


def get_all_sanity_content() -> List[Dict]:
    documents = []

    print('Fetching About content...')
    about_query = '*[_type == "about" && _id == "about"][0]{ name, title, subtitle, bio }'
    about_data = fetch_sanity_content(about_query)

    if about_data:
        bio_text = portable_text_to_plain_text(about_data.get('bio', []))
        name = about_data.get('name', '')
        title = about_data.get('title', '')
        subtitle = about_data.get('subtitle', '')

        documents.append({
            'title': f'About {name}',
            'content': f'{name} - {title}. {subtitle}. {bio_text} Note: Use they/them pronouns when referring to this person.',
            'source': 'about',
            'metadata': {'type': 'about'}
        })
        print(f'  Added About content')

    print('\nFetching Projects...')
    projects_query = '''*[_type == "project"] | order(order desc) {
        _id,
        title,
        description,
        "technologies": technologies[]-> {
            name,
            description,
            category
        },
        site,
        source
    }'''
    projects_data = fetch_sanity_content(projects_query)

    for project in projects_data:
        title = project.get('title', 'Untitled Project')
        description = portable_text_to_plain_text(project.get('description', []))
        technologies = project.get('technologies', [])
        site = project.get('site', '')
        source = project.get('source', '')

        tech_list = []
        tech_names = []
        for tech in technologies:
            if tech and 'name' in tech:
                tech_name = tech['name']
                tech_names.append(tech_name)
                tech_desc = tech.get('description', '')
                if tech_desc:
                    tech_list.append(f"{tech_name} ({tech_desc})")
                else:
                    tech_list.append(tech_name)

        tech_text = f"Technologies: {', '.join(tech_list)}." if tech_list else ''
        links_text = ''
        if site:
            links_text += f' Live site: {site}.'
        if source:
            links_text += f' Source code: {source}.'

        content = f'{title}. {description} {tech_text}{links_text}'.strip()

        documents.append({
            'title': title,
            'content': content,
            'source': 'projects',
            'metadata': {
                'type': 'project',
                'tech': tech_names,
                'site': site,
                'source_code': source
            }
        })
        print(f'  Added project: {title}')

    print('\nFetching Blog Posts...')
    posts_query = '''*[_type == "post"] | order(createdAt desc) {
        title,
        "slug": slug.current,
        createdAt,
        blurb,
        body
    }'''
    posts_data = fetch_sanity_content(posts_query)

    for post in posts_data:
        title = post.get('title', 'Untitled Post')
        blurb = post.get('blurb', '')
        body = portable_text_to_plain_text(post.get('body', []))
        slug = post.get('slug', '')

        content = f'{title}. {blurb} {body[:500]}'.strip()

        documents.append({
            'title': title,
            'content': content,
            'source': 'blog',
            'metadata': {
                'type': 'post',
                'slug': slug
            }
        })
        print(f'  Added post: {title}')

    print('\nFetching Technologies...')
    technologies_query = '''*[_type == "technology"] | order(name asc) {
        name,
        description,
        category,
        url
    }'''
    technologies_data = fetch_sanity_content(technologies_query)

    tech_by_category = {}
    for tech in technologies_data:
        category = tech.get('category', 'Other')
        if category not in tech_by_category:
            tech_by_category[category] = []
        tech_by_category[category].append(tech)

    for category, techs in tech_by_category.items():
        tech_descriptions = []
        tech_names = []
        for tech in techs:
            name = tech.get('name', '')
            desc = tech.get('description', '')
            url = tech.get('url', '')
            tech_names.append(name)
            tech_descriptions.append(f'{name}: {desc}' if desc else name)

        content = f"{category} skills and technologies Tyler has experience with: {', '.join(tech_descriptions)}. Note: Use they/them pronouns when referring to Tyler."

        documents.append({
            'title': f'{category} Technologies',
            'content': content,
            'source': 'technologies',
            'metadata': {
                'type': 'technologies',
                'category': category,
                'tech_names': tech_names
            }
        })
        print(f'  Added {len(techs)} {category} technologies')

    return documents


def create_embedding(text: str) -> List[float]:
    response = openai_client.embeddings.create(
        model='text-embedding-3-small',
        input=text
    )
    return response.data[0].embedding


def clear_existing_documents():
    print('\nClearing all existing documents...')
    try:
        result = supabase.table('documents').select('id').execute()
        if result.data and len(result.data) > 0:
            for doc in result.data:
                supabase.table('documents').delete().eq('id', doc['id']).execute()
            print(f'  Cleared {len(result.data)} existing documents')
        else:
            print('  No existing documents to clear')
    except Exception as e:
        print(f'  Error clearing documents: {e}')
        raise


def sync_to_supabase(documents: List[Dict]):
    print(f'\nSyncing {len(documents)} documents to Supabase...\n')

    for i, doc in enumerate(documents, 1):
        print(f'[{i}/{len(documents)}] Processing: {doc["title"]}')

        embedding = create_embedding(doc['content'])

        try:
            supabase.table('documents').insert({
                'title': doc['title'],
                'content': doc['content'],
                'source': doc['source'],
                'embedding': embedding,
                'metadata': doc.get('metadata', {})
            }).execute()

            print(f'  Added to database\n')
        except Exception as e:
            print(f'  Error adding to database: {e}\n')

    print(f'Successfully synced {len(documents)} documents from Sanity!')


def main():
    try:
        if not SANITY_PROJECT_ID:
            raise ValueError('SANITY_PROJECT_ID not found in .env file')

        print('Starting Sanity → Supabase sync...\n')

        documents = get_all_sanity_content()

        if not documents:
            print('No documents found in Sanity')
            return

        clear_existing_documents()
        sync_to_supabase(documents)

        print('\nSync complete!')
        print('Test it at http://localhost:5173')

    except Exception as e:
        print(f'\nError: {e}')
        print('\nMake sure:')
        print('1. Your .env file has SANITY_PROJECT_ID, SANITY_DATASET')
        print('2. Your .env file has OPENAI_API_KEY, SUPABASE_URL, and SUPABASE_KEY')
        print('3. The Supabase database schema is set up')
        print('4. Your virtual environment is activated')
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
