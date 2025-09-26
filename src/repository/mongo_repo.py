from pymongo import MongoClient
from pymongo.errors import ConfigurationError, ServerSelectionTimeoutError
from bson import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from config import Config


client = None
users_collection = None
urls_collection = None
_use_in_memory = False

try:
    client = MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=2000)

    client.server_info()
    db = client[Config.DB_NAME]
    users_collection = db.users
    urls_collection = db.urls
    try:
        users_collection.create_index('email', unique=True)
    except Exception:
        # Index creation errors shouldn't crash the app in dev
        pass
    print(f"[MongoRepository] Connected to MongoDB at {Config.MONGO_URI}, DB={Config.DB_NAME}")
except Exception:
    # Fall back to in-memory storage if MongoDB is not available.
    _use_in_memory = True
    print("[MongoRepository] Could not connect to MongoDB. Using in-memory storage for this run.")

if _use_in_memory:
    class InMemoryCollection:
        def __init__(self):
            self.docs = []

        def insert_one(self, doc):
            doc = dict(doc)
            if '_id' not in doc:
                doc['_id'] = ObjectId()
            self.docs.append(doc)
            class _R: pass
            r = _R()
            r.inserted_id = doc['_id']
            return r

        def find_one(self, filter):
            for d in self.docs:
                if self._matches(d, filter):
                    return d
            return None

        def find(self, filter):
            for d in self.docs:
                if self._matches(d, filter):
                    yield d

        def update_one(self, filter, update):
            for i, d in enumerate(self.docs):
                if self._matches(d, filter):
                    if '$set' in update:
                        for k, v in update['$set'].items():
                            d[k] = v
                        self.docs[i] = d
                    class _UR: pass
                    ur = _UR()
                    ur.matched_count = 1
                    ur.modified_count = 1
                    return ur
            class _UR: pass
            ur = _UR()
            ur.matched_count = 0
            ur.modified_count = 0
            return ur

        @staticmethod
        def _matches(doc, filter):
            # simple equality-based matcher supporting ObjectId/string comparisons
            for k, v in filter.items():
                if k not in doc:
                    return False
                dv = doc[k]
                if isinstance(dv, ObjectId) or isinstance(v, ObjectId):
                    if str(dv) != str(v):
                        return False
                else:
                    if dv != v:
                        return False
            return True

    users_collection = InMemoryCollection()
    urls_collection = InMemoryCollection()


class MongoRepository:

    @staticmethod
    def create_user(username, email, password):
        """Persist a user document with a hashed password and return its id."""
        hashed_password = generate_password_hash(password)
        user_doc = {
            'username': username,
            'email': email,
            'password': hashed_password,
            'created_at': datetime.utcnow()
        }
        result = users_collection.insert_one(user_doc)
        return str(result.inserted_id)

    @staticmethod
    def get_user_by_email(email):
        """Retrieve a user document by email (or None)."""
        return users_collection.find_one({'email': email})

    @staticmethod
    def get_user_by_id(user_id):
        """Retrieve a user document by its ObjectId string."""
        return users_collection.find_one({'_id': ObjectId(user_id)})

    @staticmethod
    def get_active_user_urls(user_id):
        """Return active (not deleted) URL documents for a user."""
        return list(urls_collection.find({'user_id': ObjectId(user_id), 'is_deleted': False}))

    @staticmethod
    def get_deleted_user_urls(user_id):
        """Return soft-deleted URL documents for a user."""
        return list(urls_collection.find({'user_id': ObjectId(user_id), 'is_deleted': True}))

    @staticmethod
    def delete_url(url_id):
        """Soft-delete a URL by setting is_deleted=True."""
        urls_collection.update_one({'_id': ObjectId(url_id)}, {'$set': {'is_deleted': True}})

    @staticmethod
    def get_url_by_short_code(short_code):
        """Return the original URL for a non-deleted short code, or None."""
        url_doc = urls_collection.find_one({'short_code': short_code, 'is_deleted': False})
        if url_doc:
            return url_doc['original_url']
        return None

    @staticmethod
    def verify_user_password(user, password):
        """Validate a plaintext password against the stored hash."""
        return check_password_hash(user['password'], password)


def get_user_urls(user_id):
    """Return all URL documents for a user regardless of is_deleted flag."""
    return list(urls_collection.find({'user_id': ObjectId(user_id)}))


def create_short_url(user_id, original_url, short_code):
    """Insert a new shortened URL document and return its id."""
    url_doc = {'user_id': ObjectId(user_id), 'original_url': original_url, 'short_code': short_code,
               'is_deleted': False, 'created_at': datetime.utcnow()}
    result = urls_collection.insert_one(url_doc)
    return str(result.inserted_id)