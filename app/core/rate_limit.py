from slowapi import Limiter
from slowapi.util import get_remote_address

# creates limiter that identifies users by IP address
limiter = Limiter(key_func=get_remote_address)
