import os
from fastapi import Header, HTTPException

ADMIN_API_KEY = os.getenv('ADMIN_API_KEY')

def require_api_key(x_api_key: str = Header(None)):
    if ADMIN_API_KEY:
        if not x_api_key or x_api_key != ADMIN_API_KEY:
            raise HTTPException(status_code=401, detail='Invalid or missing API key')
    else:
        # If no admin key configured, allow but log warning (in prod set ADMIN_API_KEY)
        pass
