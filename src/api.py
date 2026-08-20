
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from src.result_store.db import get_explanation
from src.result_store.db import init_db, create_user, authenticate_user, get_all_scans
from src.pipeline import run_pipeline

init_db()
app = FastAPI()

# allow your browser extension / frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this later to your extension's actual origin
    allow_methods=["*"],
    allow_headers=["*"],
)


class RegisterRequest(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


@app.post("/register")
def register(payload: RegisterRequest):

    user_id = create_user(payload.username, payload.password)
    if user_id is None:
        raise HTTPException(400, "Invalid credentials")
    
    return {"user_id": user_id}
    




@app.post("/login")
def login(payload: LoginRequest):
    """
    Authenticates a user. Returns their id and role if valid,
    or a 401 error if invalid.
    """
    result = authenticate_user(payload.username, payload.password)
    if result is None:
        raise HTTPException(401, "Invalid credentials")

    return result



@app.post("/analyze")
async def analyze(user_id: int, file: UploadFile):
    raw_bytes = await file.read()
    return run_pipeline(user_id, raw_bytes)



@app.get("/scans/{user_id}")
def scans(user_id: int, role: str = "user"):
    return get_all_scans(user_id, role)


@app.get("/explain/{email_id}")
def explain(email_id: int):
    result = get_explanation(email_id)
    if result is None:
        raise HTTPException(404, "No explanation found")
    return result