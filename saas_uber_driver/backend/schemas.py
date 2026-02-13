from pydantic import BaseModel
from typing import Optional, List

class CompteCreate(BaseModel):
    nom: str
    email: str
    telephone: str

class Compte(CompteCreate):
    id: int
    documents: Optional[List[str]] = None
    statut: str
