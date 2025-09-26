from werkzeug.exceptions import BadRequest
from src.repository.mongo_repo import MongoRepository

class AuthService:
    @staticmethod
    def register_user(username, email, password):
        if not username or not email or not password:
            raise BadRequest("All fields are required.")
        if MongoRepository.get_user_by_email(email):
            raise BadRequest("Email already registered.")
        return MongoRepository.create_user(username, email, password)

    @staticmethod
    def login_user(email, password):
        user = MongoRepository.get_user_by_email(email)
        if user and MongoRepository.verify_user_password(user, password):
            return user
        return None

    @staticmethod
    def logout():
        return True