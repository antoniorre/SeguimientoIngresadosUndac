import os
from datetime import timedelta
from dotenv import load_dotenv
from sqlalchemy.engine import URL
load_dotenv()
class Config:
    # La instalación actual pertenece únicamente a la Escuela de Sistemas.
    SCHOOL_ONLY = os.getenv('SCHOOL_ONLY', 'true').lower() == 'true'
    SCHOOL_NAME = os.getenv('SCHOOL_NAME', 'Escuela de Sistemas y Computación')
    SCHOOL_FACULTY_NAME = os.getenv('SCHOOL_FACULTY_NAME', 'Facultad de Ingeniería de Sistemas')
    SCHOOL_PROGRAM_NAME = os.getenv('SCHOOL_PROGRAM_NAME', 'Ingeniería de Sistemas y Computación')
    REQUIRE_EMAIL_VERIFICATION = os.getenv('REQUIRE_EMAIL_VERIFICATION', 'false').lower() == 'true'
    SECRET_KEY = os.getenv('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL') or URL.create(
        'mysql+pymysql', username=os.getenv('DB_USER', 'egresados'),
        password=os.getenv('DB_PASSWORD'), host=os.getenv('DB_HOST', 'db'),
        port=int(os.getenv('DB_PORT', '3306')), database=os.getenv('DB_NAME', 'seguimiento_egresados'))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True, 'pool_recycle': 280}
    DEMO_EPHEMERAL = os.getenv('DEMO_EPHEMERAL', 'false').lower() == 'true'
    MAIL_PROVIDER = os.getenv('MAIL_PROVIDER', 'smtp')
    BREVO_API_KEY = os.getenv('BREVO_API_KEY')
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'app', 'static', 'uploads')
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.getenv('COOKIE_SECURE', 'false').lower() == 'true'
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    TRUSTED_HOSTS = os.getenv('TRUSTED_HOSTS', 'localhost,127.0.0.1,flask').split(',')
    MAIL_SERVER = os.getenv('MAIL_SERVER')
    MAIL_PORT = int(os.getenv('MAIL_PORT', '587'))
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.getenv('MAIL_USERNAME')
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.getenv('MAIL_DEFAULT_SENDER')
