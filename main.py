from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from dotenv import load_dotenv
from jose import jwt, JWTError
import os
import requests

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

app = FastAPI(title="Nova Syndicate API", version="0.2.0")

# CORS pour le frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

KEYCLOAK_URL = "https://keycloak.local:31128"
REALM = "assurance"
ISSUER = f"{KEYCLOAK_URL}/realms/{REALM}"
JWKS_URL = f"{ISSUER}/protocol/openid-connect/certs"

jwks_cache = None

def get_jwks():
    global jwks_cache
    if jwks_cache is None:
        response = requests.get(JWKS_URL, verify=False)
        jwks_cache = response.json()
    return jwks_cache

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        jwks = get_jwks()
        payload = jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            issuer=ISSUER,
            options={"verify_aud": False}
        )
        return payload
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token invalide: {str(e)}"
        )

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def root():
    return {"message": "Nova Syndicate API is running"}

@app.get("/me")
def get_me(user: dict = Depends(verify_token)):
    return {
        "username": user.get("preferred_username"),
        "email": user.get("email"),
        "name": user.get("name"),
        "roles": user.get("realm_access", {}).get("roles", [])
    }

@app.get("/collaborateurs")
def get_collaborateurs(db: Session = Depends(get_db), user: dict = Depends(verify_token)):
    result = db.execute(text("SELECT * FROM collaborateurs ORDER BY id_collaborateur"))
    return [dict(row) for row in result.mappings().all()]

@app.get("/clients")
def get_clients(db: Session = Depends(get_db), user: dict = Depends(verify_token)):
    result = db.execute(text("SELECT * FROM clients ORDER BY id_client"))
    return [dict(row) for row in result.mappings().all()]

@app.get("/commandes")
def get_commandes(db: Session = Depends(get_db), user: dict = Depends(verify_token)):
    result = db.execute(text("SELECT * FROM commandes ORDER BY id_commande"))
    return [dict(row) for row in result.mappings().all()]

@app.get("/produits_medicaux")
def get_produits_medicaux(db: Session = Depends(get_db), user: dict = Depends(verify_token)):
    result = db.execute(text("SELECT * FROM produits_medicaux"))
    return [dict(row) for row in result.mappings().all()]

@app.get("/produits_aerospatiaux")
def get_produits_aerospatiaux(db: Session = Depends(get_db), user: dict = Depends(verify_token)):
    result = db.execute(text("SELECT * FROM produits_aerospatiaux"))
    return [dict(row) for row in result.mappings().all()]