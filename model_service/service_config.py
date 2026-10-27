import os
from pathlib import Path
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
LAB_ROOT = ROOT
BASE_MODEL = os.getenv('BASE_MODEL', str(ROOT / 'models/base'))
ADAPTER_PATH = os.getenv('ADAPTER_PATH', '')
MODEL_VERSION = os.getenv('MODEL_VERSION', 'enterprise-service')
DEVICE = os.getenv('DEVICE', 'cpu')
DEFAULT_MAX_NEW_TOKENS = 128
DEFAULT_TEMPERATURE = 0.0
