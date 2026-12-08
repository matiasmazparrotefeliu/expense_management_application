import jwt
from fastapi import Request
from fastapi.responses import JSONResponse
from jwt import InvalidTokenError
from sqlalchemy.orm import Session, joinedload
from starlette.middleware.base import BaseHTTPMiddleware

from .security import ALGORITHM, SECRET_KEY
from ..db.config import SessionLocal
from ..models import User

# Rutas públicas que nunca fallan por un token vencido/malformado: el middleware
# las deja pasar sin decodificar el Authorization header.
PUBLIC_ROUTES = {
    ("POST", "/users/login"),
    ("POST", "/users/new"),
    ("GET", "/health"),
    ("GET", "/docs"),
    ("GET", "/redoc"),
    ("GET", "/openapi.json"),
}

class LoadUserData(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.SECRET_KEY = SECRET_KEY
        self.ALGORITHM = ALGORITHM

    async def dispatch(self, request: Request, call_next):
        """Decode the Bearer JWT (if any) and populate `request.state.user`
        (as a dict) for downstream routes/services. User accounts are eagerly
        loaded to avoid lazy-loading surprises in route handlers.

        Public routes are exempt from token validation: an expired or malformed
        Authorization header never blocks them. A `sub` claim that cannot be
        converted to an integer returns 401 instead of 500."""
        request.state.user = None

        if request.method == "OPTIONS":
            return await call_next(request)

        if (request.method, request.url.path) in PUBLIC_ROUTES:
            return await call_next(request)

        auth_header = request.headers.get("Authorization")
        print("------------------AUTH HEADER--------------")
        print("Auth header received")
        if auth_header:
            parts = auth_header.split(" ")
            if len(parts) != 2 or parts[0] != "Bearer":
                return JSONResponse(content={"detail": "Invalid token"}, status_code=401)
            token = parts[1]
            try:
                payload = jwt.decode(token, self.SECRET_KEY, algorithms=[self.ALGORITHM])
                print("------------------PAYLOAD--------------")
                print("Payload decoded")
                user_id = payload.get("sub")
                print("------------------USER ID--------------")
                print("User id extracted from token")
                if user_id:
                    try:
                        uid = int(user_id)
                    except (ValueError, TypeError):
                        return JSONResponse(content={"detail": "Invalid token"}, status_code=401)
                    db: Session = SessionLocal()
                    try:
                        user = db.query(User).options(
                            joinedload(User.accounts)
                        ).filter(User.id == uid).first()
                        if not user:
                            return JSONResponse(content={"detail": "User not found"}, status_code=401)

                        request.state.user = user.to_dict()
                    finally:
                        db.close()
            except InvalidTokenError:
                return JSONResponse(content={"detail": "Invalid token"}, status_code=401)
        print("---------------------------------REQUEST.STATE------------------------------------")
        print("Request state populated")
        response = await call_next(request)
        print("------------------RESPONSE--------------")
        print(response.status_code)
        return response
