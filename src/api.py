
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from src.result_store.db import set_security_question, verify_security_answer, update_password, get_security_question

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
limiter = Limiter(key_func=get_remote_address)
app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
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

class SecurityQuestionRequest(BaseModel):
    username: str
    question: str
    answer: str

class VerifyAnswerRequest(BaseModel):
    username: str
    answer: str

class ResetPasswordRequest(BaseModel):
    user_id: int
    new_password: str

class RegisterRequest(BaseModel):
    username: str
    password: str
    security_question: str
    security_answer: str

class SetSecurityQuestionRequest(BaseModel):
    user_id: int
    question: str
    answer: str

class ManualScanRequest(BaseModel):
    url: str


@app.post("/login")
@limiter.limit("5/minute")
def login(request: Request, payload: LoginRequest):
    """
    Authenticates a user. Returns their id and role if valid,
    or a 401 error if invalid.
    """
    result = authenticate_user(payload.username, payload.password)
    if result is None:
        raise HTTPException(401, "Invalid credentials")

    return result



@app.post("/analyze")
@limiter.limit("10/minute")
async def analyze(request: Request, user_id: int, file: UploadFile):
    raw_bytes = await file.read()
    return run_pipeline(user_id, raw_bytes)



@app.get("/scans/{user_id}")
def scans(request: Request, user_id: int, role: str = "user"):
    return get_all_scans(user_id, role)


@app.get("/explain/{email_id}")
def explain(request: Request, email_id: int):
    result = get_explanation(email_id)
    if result is None:
        raise HTTPException(404, "No explanation found")
    return result


@app.post("/imap-fetch")
@limiter.limit("3/minute")
def imap_fetch(request: Request, payload: ImapRequest, user_id: int):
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
@limiter.limit("2/minute")
def start_deep_scan(request: Request, email_id: int):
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
def deep_scan_result(request: Request, email_id: int):
    """
    Returns the saved deep scan result for an email, if one exists.
    """
    result = get_deep_scan(email_id)

    if result is None:
        raise HTTPException(404, "No deep scans found")
    
    return result

@app.get("/security-question/{username}")
def security_question(username: str):

    result = get_security_question(username)

    if result is None:
        raise HTTPException(404, "No security question found for this username")
    
    return {"question": result}


@app.post("/verify-answer")
def verify_answer(payload: VerifyAnswerRequest):

    result = verify_security_answer(payload.username, payload.answer)

    if result is None:
        raise HTTPException(401, "Incorrect Security Answer")
    return {"user_id": result}


@app.post("/reset-password")
def reset_password(payload: ResetPasswordRequest):

    update_password(payload.user_id, payload.new_password)

    return {"message": "Password updated successfully"}

@app.post("/register")
@limiter.limit("3/minute")
def register(request: Request, payload: RegisterRequest):
    user_id = create_user(payload.username, payload.password)

    if user_id is None:
        raise HTTPException(400, "Invalid credentials")

    set_security_question(user_id, payload.security_question, payload.security_answer)

    return {"user_id": user_id}

@app.post("/set-security-question")
def set_question(payload: SetSecurityQuestionRequest):
    """
    Sets or updates a user's security question.
    """
    set_security_question(payload.user_id, payload.question, payload.answer)
    return {"message": "Security question set successfully"}

@app.post("/manual-deep-scan")
@limiter.limit("5/minute")
def manual_deep_scan(request: Request, payload: ManualScanRequest, user_id: int):

    result = run_sandboxed_scan(payload.url)
    return result