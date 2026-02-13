import os
import threading
import time
import logging
from typing import List, Optional
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import JSONResponse
from cryptography.fernet import Fernet
import smtplib
from email.mime.text import MIMEText
import requests

# Charger .env
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR.parent / '.env')

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# DB
from .database import conn, cursor

# Uploads
UPLOAD_DIR = BASE_DIR / '..' / 'uploads'
UPLOAD_DIR = UPLOAD_DIR.resolve()
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Encryption (optional)
ENCRYPTION_KEY = os.getenv('ENCRYPTION_KEY')
cipher = None
if ENCRYPTION_KEY:
    try:
        cipher = Fernet(ENCRYPTION_KEY.encode())
    except Exception as e:
        logger.warning('ENCRYPTION_KEY invalide: %s', e)

# App
app = FastAPI(title='SaaS Uber Driver - MVP')

# CORS simple pour développement / déploiement rapide (ajuster en production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBasic()

def verifier_admin(credentials: HTTPBasicCredentials = Depends(security)):
    correct_username = os.getenv('ADMIN_USERNAME', 'admin')
    correct_password = os.getenv('ADMIN_PASSWORD', 'password')
    if credentials.username != correct_username or credentials.password != correct_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Accès refusé',
            headers={'WWW-Authenticate': 'Basic'},
        )
    return True

# Utility functions

def chiffrer(texte: str) -> str:
    if not cipher:
        return texte
    return cipher.encrypt(texte.encode()).decode()

def dechiffrer(texte: str) -> str:
    if not cipher:
        return texte
    return cipher.decrypt(texte.encode()).decode()


def envoyer_email(destinataire: str, sujet: str, corps: str):
    host = os.getenv('EMAIL_HOST')
    port = os.getenv('EMAIL_PORT')
    user = os.getenv('EMAIL_USER')
    password = os.getenv('EMAIL_PASSWORD')
    if not host or not port or not user or not password:
        logger.info('SMTP non configuré — email non envoyé')
        return
    try:
        msg = MIMEText(corps)
        msg['Subject'] = sujet
        msg['From'] = user
        msg['To'] = destinataire
        with smtplib.SMTP(host, int(port)) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
    except Exception as e:
        logger.error('Erreur envoi email: %s', e)


def creer_compte_uber(nom: str, email: str, telephone: str, documents: List[str]):
    token = os.getenv('UBER_ACCESS_TOKEN')
    if not token:
        logger.info('UBER_ACCESS_TOKEN non présent — saut appel API Uber')
        return None
    UBER_API_URL = 'https://api.uber.com/v1/drivers'
    try:
        resp = requests.post(UBER_API_URL, headers={'Authorization': f'Bearer {token}'}, json={
            'first_name': nom,
            'email': email,
            'phone_number': telephone,
        }, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        logger.error('Erreur API Uber: %s', e)
        raise


def simuler_verification(compte_id: int):
    time.sleep(10)  # délai réduit pour le dev
    try:
        cursor.execute("UPDATE comptes SET statut = 'actif' WHERE id = ?", (compte_id,))
        conn.commit()
        logger.info(f'Compte {compte_id} activé après vérification.')
    except Exception as e:
        logger.error('Erreur activation compte %s: %s', compte_id, e)


@app.post('/comptes/')
async def creer_compte(
    nom: str = Form(...),
    email: str = Form(...),
    telephone: str = Form(...),
    documents: List[UploadFile] = File(...)
):
    try:
        # Sauvegarder documents
        document_paths = []
        for doc in documents:
            safe_name = f"{int(time.time())}_{doc.filename}"
            path = UPLOAD_DIR / safe_name
            with open(path, 'wb') as f:
                f.write(await doc.read())
            document_paths.append(str(path))

        telephone_stored = chiffrer(telephone)

        cursor.execute(
            "INSERT INTO comptes (nom, email, telephone, documents) VALUES (?, ?, ?, ?)",
            (nom, email, telephone_stored, ",".join(document_paths))
        )
        compte_id = cursor.lastrowid
        conn.commit()

        # Tentative appel Uber (si configuré)
        try:
            uber_resp = creer_compte_uber(nom, email, telephone, document_paths)
            if uber_resp is not None:
                logger.info('Réponse Uber: %s', uber_resp)
        except Exception as e:
            logger.warning('Échec appel Uber: %s', e)

        # Envoi email (non bloquant)
        threading.Thread(target=envoyer_email, args=(email, 'Création de votre compte Uber Driver', f'Bonjour {nom}, votre compte est en cours de création.')) .start()

        # Lancer vérification asynchrone
        threading.Thread(target=simuler_verification, args=(compte_id,)).start()

        return JSONResponse({
            'id': compte_id,
            'nom': nom,
            'email': email,
            'telephone': telephone,
            'documents': document_paths,
            'statut': 'en_attente'
        })

    except Exception as e:
        logger.exception('Erreur création compte: %s', e)
        raise HTTPException(status_code=500, detail='Erreur serveur')


@app.get('/comptes/')
def lister_comptes(statut: Optional[str] = None, auth: bool = Depends(verifier_admin)):
    query = 'SELECT * FROM comptes'
    params = ()
    if statut:
        query += ' WHERE statut = ?'
        params = (statut,)
    cursor.execute(query, params)
    comptes = cursor.fetchall()
    result = []
    for c in comptes:
        tel = c[3]
        try:
            tel = dechiffrer(tel)
        except Exception:
            pass
        docs = c[4].split(',') if c[4] else []
        result.append({
            'id': c[0], 'nom': c[1], 'email': c[2], 'telephone': tel, 'documents': docs, 'statut': c[5]
        })
    return result


@app.get('/comptes/{compte_id}')
def get_compte(compte_id: int, auth: bool = Depends(verifier_admin)):
    cursor.execute('SELECT * FROM comptes WHERE id = ?', (compte_id,))
    c = cursor.fetchone()
    if not c:
        raise HTTPException(status_code=404, detail='Compte non trouvé')
    tel = c[3]
    try:
        tel = dechiffrer(tel)
    except Exception:
        pass
    docs = c[4].split(',') if c[4] else []
    return {'id': c[0], 'nom': c[1], 'email': c[2], 'telephone': tel, 'documents': docs, 'statut': c[5]}


@app.post('/comptes/{compte_id}/reessayer')
def reessayer_verification(compte_id: int, auth: bool = Depends(verifier_admin)):
    cursor.execute("UPDATE comptes SET statut = 'en_attente' WHERE id = ?", (compte_id,))
    conn.commit()
    threading.Thread(target=simuler_verification, args=(compte_id,)).start()
    return {'message': f'Nouvelle vérification lancée pour le compte {compte_id}'}
