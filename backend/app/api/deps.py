from fastapi import Header, HTTPException, status
from app.core.supabase import verify_token

async def get_current_user(authorization: str = Header(None)):
    """
    FastAPI dependency to extract and verify the Supabase user from the JWT Bearer token.
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header is required"
        )
        
    try:
        parts = authorization.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise ValueError("Authorization header must be: 'Bearer <token>'")
        jwt_token = parts[1]
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
        
    try:
        user = verify_token(jwt_token)
        # Return user details, usually including user.id, user.email, etc.
        return user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
