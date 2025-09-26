import random
import string
from src.repository.mongo_repo import MongoRepository, create_short_url, get_user_urls
from werkzeug.exceptions import BadRequest


def generate_short_code(length=6):
    letters = string.ascii_letters + string.digits
    return ''.join(random.choice(letters) for _ in range(length))


class UrlService:
    @staticmethod
    def shorten_url(original_url, user_id):
        if not original_url.startswith(('http://', 'https://')):
            raise BadRequest("URL must start with http:// or https://")
        short_code = generate_short_code()
        create_short_url(user_id, original_url, short_code)
        return short_code

    @staticmethod
    def get_user_history(user_id):
        return get_user_urls(user_id)

    @staticmethod
    def get_active_history(user_id):
        return MongoRepository.get_active_user_urls(user_id)

    @staticmethod
    def get_deleted_history(user_id):
        return MongoRepository.get_deleted_user_urls(user_id)

    @staticmethod
    def delete_url(url_id):
        MongoRepository.delete_url(url_id)