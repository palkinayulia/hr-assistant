from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from ..models import User
from ..repositories.data_repository import DataRepository


class AuthService:

    ALGORITHM = "HS256"

    def __init__(
        self,
        repository: DataRepository,
        secret_key: str
    ):
        self.repository = repository
        self.secret_key = secret_key
        self.password_hash = PasswordHash.recommended()

    def login(
        self,
        email: str,
        password: str
    ) -> str | None:

        user = self.repository.find_user_by_email(email)

        if user is None:
            return None

        if not self.password_hash.verify(
            password,
            user.password_hash
        ):
            return None

        payload = {
            "sub": str(user.id),
            "exp": datetime.now(timezone.utc)
            + timedelta(hours=1)
        }

        return jwt.encode(
            payload,
            self.secret_key,
            algorithm=self.ALGORITHM
        )

    def authenticate(
        self,
        token: str
    ) -> User | None:

        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.ALGORITHM],
                options={"require": ["sub", "exp"]}
            )

            user_id = int(payload["sub"])

        except (jwt.InvalidTokenError, ValueError, TypeError):
            return None

        return self.repository.find_user(user_id)
