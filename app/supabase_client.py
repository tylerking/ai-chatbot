from supabase import create_client, Client
from app.config import settings


class SupabaseClient:
    def __init__(self):
        self.client: Client = create_client(
            settings.supabase_url,
            settings.supabase_key
        )

    def search_similar(self, query_embedding: list[float], limit: int = 5):
        try:
            response = self.client.rpc(
                'match_documents',
                {
                    'query_embedding': query_embedding,
                    'match_threshold': 0.5,
                    'match_count': limit
                }
            ).execute()

            return response.data if response.data else []
        except Exception as e:
            print(f'Error searching documents: {e}')
            return []

    def get_all_documents(self):
        try:
            response = self.client.table('documents').select('*').execute()
            return response.data if response.data else []
        except Exception as e:
            print(f'Error fetching documents: {e}')
            return []


supabase_client = SupabaseClient()
