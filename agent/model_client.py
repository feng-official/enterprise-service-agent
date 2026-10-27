import os
import sys
import requests
from config import MODEL_API, MODEL_TIMEOUT, MAX_NEW_TOKENS, TEMPERATURE

class ModelClient:

    def __init__(self, base_url=None, timeout=None):
        self.base_url = (base_url or MODEL_API).rstrip('/')
        self.timeout = timeout or MODEL_TIMEOUT
        self.session = requests.Session()
        self.session.trust_env = False

    def health(self):
        resp = self.session.get(self.base_url + '/health', timeout=10)
        resp.raise_for_status()
        return resp.json()

    def chat(self, message, max_new_tokens=None, temperature=None):
        payload = {'message': message, 'max_new_tokens': max_new_tokens or MAX_NEW_TOKENS, 'temperature': TEMPERATURE if temperature is None else temperature}
        resp = self.session.post(self.base_url + '/chat', json=payload, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        return data.get('answer', '')

    def chat_raw(self, message, max_new_tokens=None, temperature=None):
        payload = {'message': message, 'max_new_tokens': max_new_tokens or MAX_NEW_TOKENS, 'temperature': TEMPERATURE if temperature is None else temperature}
        resp = self.session.post(self.base_url + '/chat', json=payload, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()
