# SaaS Uber Driver Automation (MVP)

Projet minimal pour automatiser la création et la gestion de comptes Uber Driver.

Structure:
- frontend/: pages HTML (index + admin)
- backend/: FastAPI app
- scripts/: utilitaires (backup, automation placeholders)

Installation rapide:

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # remplir les variables
uvicorn saas_uber_driver.backend.main:app --reload
```

Points importants:
- Respecter la légalité : préférez l'API officielle Uber.
- Ne stockez pas d'informations sensibles sans consentement (RGPD).
