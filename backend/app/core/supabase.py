from supabase import create_client, Client
from app.core.config import settings

def get_supabase_client(use_service_role: bool = False) -> Client:
    """Initializes and returns a Supabase client. Exposes Service Role capabilities if requested."""
    url = settings.SUPABASE_URL
    key = settings.SUPABASE_SERVICE_ROLE_KEY if use_service_role else settings.SUPABASE_ANON_KEY
    if not url or not key:
        raise ValueError("Supabase configuration (VITE_SUPABASE_URL and key) is not fully set in .env")
    return create_client(url, key)

def verify_token(jwt_token: str):
    """Verifies a Supabase JWT token against the Supabase API and returns the user object."""
    # We use the standard anon key client for token verification
    client = get_supabase_client(use_service_role=False)
    try:
        response = client.auth.get_user(jwt_token)
        if response and response.user:
            return response.user
        raise ValueError("No user found for this token")
    except Exception as e:
        raise ValueError(f"Supabase JWT validation failed: {str(e)}")
