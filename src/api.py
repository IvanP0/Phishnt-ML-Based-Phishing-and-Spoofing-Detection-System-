
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from src.result_store.db import get_explanation
from src.result_store.db import init_db, create_user, authenticate_user, get_all_scans
from src.pipeline import run_pipeline
from src.threat_intelligence.sandbox_scanner import run_sandboxed_scan
from src.result_store.db import save_deep_scan, get_deep_scan, get_email_links
from src.feature_engineering.tokenizer_utils import extract_domain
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

@app.post("/deep-scan/{email_id}")
def start_deep_scan(email_id: int):
    """
    Runs a sandboxed deep scan on the given email's link and saves
    the result. This is synchronous and can take up to ~30 seconds.
    """
    link_list = get_email_links(email_id)
    if not link_list:
        raise HTTPException(400, f"No links found in this email")
    result = run_sandboxed_scan(link_list[0])
    save_deep_scan(email_id, result)

    return result


@app.get("/deep-scan-result/{email_id}")
def deep_scan_result(email_id: int):
    """
    Returns the saved deep scan result for an email, if one exists.
    """
    result = get_deep_scan(email_id)
    if result is None:
        raise HTTPException(404, "No deep scans found")
    return result