import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'loan_prediction_management_system_secure_secret_key_2026'
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'database.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    
    # Model configuration
    MODEL_PATH = os.path.join(BASE_DIR, 'model', 'loan_predictor.pkl')
    METADATA_PATH = os.path.join(BASE_DIR, 'model', 'model_metadata.json')
