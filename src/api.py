
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from src.result_store.db import get_explanation
from src.result_store.db import init_db, create_user, authenticate_user, get_all_scans
from src.pipeline import run_pipeline

from src.ingestion.imap_client import connect_to_mailbox, fetch_unread_emails
from src.pipeline import run_pipeline_on_email

init_db()
app = FastAPI()

# allow your browser extension / frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this later to your extension's actual origin
    allow_methods=["*"],
    allow_headers=["*"],
)

class ImapRequest(BaseModel):
    host: str
    username: str
    password: str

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


@app.post("/imap-fetch")
def imap_fetch(payload: ImapRequest, user_id: int):
    """
    Connects to a user's mailbox, fetches unread emails, and runs
    each one through the detection pipeline.
    """
    try:
        mail = connect_to_mailbox(payload.host, payload.username, payload.password, folder = "INBOX")
    except Exception as e:
        raise HTTPException(400, f"Could not connect to mailbox: {str(e)}")
    
    emails = fetch_unread_emails(mail)
    mail.logout()

    result_list = []
    for email in emails:
        result = run_pipeline_on_email(user_id, email)
        result_list.append(result)


    return {
        "fetched": len(emails),
        "results": result_list
    }