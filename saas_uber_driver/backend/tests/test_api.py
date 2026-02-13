import pytest
import time
from fastapi.testclient import TestClient
from saas_uber_driver.backend.main import app, conn, cursor

client = TestClient(app)

def test_creer_compte_minimal():
    # Utilise multipart/form-data pour simuler upload
    files = {
        'documents': ('test.txt', b'hello')
    }
    data = {'nom': 'Test', 'email': f'test+{int(time.time())}@example.com', 'telephone': '0612345678'}
    response = client.post('/comptes/', data=data, files=files)
    assert response.status_code == 200
    assert 'statut' in response.json()


def test_lister_comptes_requires_auth():
    response = client.get('/comptes/')
    assert response.status_code == 401
