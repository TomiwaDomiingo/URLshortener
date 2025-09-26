import os


class Config:
    MONGO_URI = os.environ.get('MONGO_URI') or 'mongodb://localhost:27017/url_shortener'


    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret'
    DB_NAME = 'url_shortener'