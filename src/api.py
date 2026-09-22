from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request, Depends
from fastapi import FastAPI, HTTPException, UploadFile, Response
from fastapi.middleware.cors import CORSMiddleware
import io
from src.pipeline import tfidf_vectorizer, ngram_vectorizer
import base64
import joblib
import sqlite3
from datetime import datetime
from src.dashboard.auth import create_access_token
from fastapi.security import HTTPBearer
import jwt
import os
from src.dashboard.auth import create_access_token, imap_encrypt, imap_decrypt
import csv
from src.result_store.db import (
    set_security_question,
    verify_security_answer,
    update_password,
    get_security_question,
    get_scans_for_export,
)
from pydantic import BaseModel
from src.result_store.db import (
    get_explanation,
    set_totp_secret,
    is_mfa_enabled,
    enable_mfa,
    get_totp_secret,
)
from src.result_store.db import (
    init_db,
    create_user,
    authenticate_user,
    get_all_scans,
    check_mfa,
    delete_scan,
    delete_account,
    get_audit_log,
    log_action,
    health_check,
    check_user,
    save_imap_creds,
    fetch_imap_creds,
)
from src.pipeline import run_pipeline
from src.threat_intelligence.sandbox_scanner import run_sandboxed_scan
from src.result_store.db import save_deep_scan, get_deep_scan, get_email_links
from src.feature_engineering.tokenizer_utils import extract_domain
from src.ingestion.imap_client import connect_to_mailbox, fetch_unread_emails
from src.pipeline import run_pipeline_on_email
from src.mfa import generate_totp_secret, generate_qr, get_totp_uri, verify_totp

init_db()

security = HTTPBearer()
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


def get_current_user(credentials=Depends(security)):
    try:
        user_dict = jwt.decode(
            credentials.credentials,
            os.getenv("SECRET_KEY"),
            algorithms=[os.getenv("ALGORITHM")],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Expired Token, please login again")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid Token")

    if check_user(user_dict["user_id"]):
        return {
            "user_id": user_dict["user_id"],
            "role": user_dict["role"],
            "username": user_dict["username"],
        }
    else:
        raise HTTPException(401, "Error while handling the access token")


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: str | None = None


class ImapRequest(BaseModel):
    host: str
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


class MfaSetupRequest(BaseModel):
    user_id: int
    username: str


class MfaVerifyRequest(BaseModel):
    code: str


class MfaLoginRequest(BaseModel):
    username: str
    password: str
    code: str


class ImapUpdate(BaseModel):
    host: str
    username: str
    password: str


class MfaVerifyCodeRequest(BaseModel):
    code: str


@app.post("/login")
@limiter.limit("5/minute")
def login(request: Request, payload: LoginRequest):
    result = authenticate_user(payload.username, payload.password)
    if result is None:
        raise HTTPException(401, "Invalid credentials")

    if is_mfa_enabled(result["id"]):
        raise HTTPException(401, "MFA required. Use /login-mfa instead.")

    log_action(
        f"login:{payload.username}", datetime.now().isoformat(), user_id=result["id"]
    )
    token = create_access_token(
        {
            "user_id": result["id"],
            "role": result["role"],
            "username": payload.username,
        }
    )
    return {"access_token": token}


@app.post("/analyze")
@limiter.limit("10/minute")
async def analyze(
    request: Request, file: UploadFile, current_user=Depends(get_current_user)
):
    raw_bytes = await file.read()
    return run_pipeline(current_user["user_id"], raw_bytes)


@app.get("/scans")
def scans(current_user=Depends(get_current_user)):
    return get_all_scans(current_user["user_id"], current_user["role"])


@app.get("/explain/{email_id}")
def explain(request: Request, email_id: int):
    result = get_explanation(email_id)
    if result is None:
        raise HTTPException(404, "No explanation found")
    return result


@app.post("/csv-fetch")
@limiter.limit("3/minute")
def create_csv(request: Request, current_user=Depends(get_current_user)):
    email_list = get_scans_for_export(current_user["user_id"])
    output = io.StringIO()
    writer = csv.writer(output)
    try:
        writer.writerow(
            ["Sender", "Subject", "Received At", "Probability", "Risk Tier"]
        )
        for item in email_list:
            writer.writerow(item)

        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=scan_export.csv"},
        )
    except Exception:
        raise HTTPException(
            500,
            "Internal system error when exporting the csv file, please try again later",
        )


@app.post("/imap-fetch")
@limiter.limit("3/minute")
def imap_fetch(
    request: Request, payload: ImapRequest, current_user=Depends(get_current_user)
):
    """
    Connects to a user's mailbox, fetches unread emails, and runs
    each one through the detection pipeline.
    """
    try:
        mail = connect_to_mailbox(
            payload.host, payload.username, payload.password, folder="INBOX"
        )
    except Exception as e:
        raise HTTPException(400, f"Could not connect to mailbox: {str(e)}")

    emails = fetch_unread_emails(mail)
    mail.logout()

    result_list = []
    for email in emails:
        result = run_pipeline_on_email(current_user["user_id"], email, source="imap")
        result_list.append(result)

    return {"fetched": len(emails), "results": result_list}


@app.post("/imap-update")
def imap_update(payload: ImapUpdate, current_user=Depends(get_current_user)):

    password_enc = imap_encrypt(payload.password)
    save_imap_creds(
        current_user["user_id"], payload.host, payload.username, password_enc
    )

    return {"message": "Imap password updated successfully"}


@app.post("/imap-fetch-saved")
@limiter.limit("3/minute")
def imap_fetch_saved(request: Request, current_user=Depends(get_current_user)):
    """
    Connects to a user's mailbox using previously saved, encrypted
    credentials, fetches unread emails, and runs each through the
    detection pipeline.
    """
    imap_dict = fetch_imap_creds(current_user["user_id"])

    if not imap_dict:
        raise HTTPException(
            404, "No saved mailbox credentials found. Please connect a mailbox first."
        )

    decrypted_pass = imap_decrypt(imap_dict["encrypted_password"])

    try:
        mail = connect_to_mailbox(
            imap_dict["host"], imap_dict["email"], decrypted_pass, folder="INBOX"
        )
    except Exception as e:
        raise HTTPException(400, f"Could not connect to mailbox: {str(e)}")

    emails = fetch_unread_emails(mail)
    mail.logout()

    result_list = []
    for email in emails:
        result = run_pipeline_on_email(current_user["user_id"], email, source="imap")
        result_list.append(result)

    return {"fetched": len(emails), "results": result_list}


@app.get("/imap-status")
def imap_status(current_user=Depends(get_current_user)):
    creds = fetch_imap_creds(current_user["user_id"])
    return {"has_saved_credentials": creds is not None}


@app.post("/deep-scan/{email_id}")
@limiter.limit("2/minute")
def start_deep_scan(
    request: Request, email_id: int, current_user=Depends(get_current_user)
):
    """
    Runs a sandboxed deep scan on the given email's link and saves
    the result. This is synchronous and can take up to ~30 seconds.
    """
    link_list = get_email_links(email_id, current_user["user_id"])

    if not link_list:
        raise HTTPException(400, f"No links found in this email")
    result = run_sandboxed_scan(link_list[0])
    save_deep_scan(email_id, result)

    return result


@app.get("/deep-scan-result/{email_id}")
def deep_scan_result(
    request: Request, email_id: int, current_user=Depends(get_current_user)
):
    """
    Returns the saved deep scan result for an email, if one exists.
    """
    result = get_deep_scan(email_id, current_user["user_id"])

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
def set_question(
    payload: SetSecurityQuestionRequest, current_user=Depends(get_current_user)
):
    """
    Sets or updates a user's security question.
    """
    set_security_question(current_user["user_id"], payload.question, payload.answer)
    return {"message": "Security question set successfully"}


@app.post("/manual-deep-scan")
@limiter.limit("5/minute")
def manual_deep_scan(
    request: Request, payload: ManualScanRequest, current_user=Depends(get_current_user)
):

    result = run_sandboxed_scan(payload.url)
    return result


@app.post("/mfa/setup")
def mfa_setup(payload: MfaSetupRequest, current_user=Depends(get_current_user)):
    """
    Generates a new TOTP secret for a user and returns a QR code
    (as base64) for them to scan with their authenticator app.
    """

    secret = generate_totp_secret()
    set_totp_secret(current_user["user_id"], secret)
    url = get_totp_uri(secret, current_user["username"])

    img = generate_qr(url)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()

    return {"qr_code": qr_base64}


@app.post("/mfa/verify-setup")
def mfa_verify_setup(payload: MfaVerifyRequest, current_user=Depends(get_current_user)):
    """
    Verifies the first code during setup. If correct, enables MFA
    for this user permanently.
    """
    stored_secret = get_totp_secret(current_user["user_id"])

    check = verify_totp(stored_secret, payload.code)

    if not check:
        raise HTTPException(401, "Invalid code")

    enable_mfa(current_user["user_id"])
    return {"message": "MFA enabled successfully"}


@app.post("/login-mfa")
def login_mfa(payload: MfaLoginRequest):
    """
    Login variant for users with MFA enabled: checks username/password
    AND the TOTP code together.
    """
    result = authenticate_user(payload.username, payload.password)

    if result is None:
        raise HTTPException(401, "Invalid credentials")

    user_id = result["id"]

    if is_mfa_enabled(user_id):

        stored_secret = get_totp_secret(user_id)

        if not verify_totp(stored_secret, payload.code):
            raise HTTPException(401, "Invalid MFA code")

    log_action(
        f"login:{payload.username}", datetime.now().isoformat(), user_id=result["id"]
    )
    token = create_access_token(
        {
            "user_id": result["id"],
            "role": result["role"],
            "username": payload.username,
        }
    )
    return {"access_token": token}


@app.get("/mfa-status/{username}")
def mfa_status(username: str):
    """
    Checks if a user has MFA enabled, without authenticating them.
    Used by the frontend to decide whether to show the code field.
    """
    return check_mfa(username)


@app.delete("/scans/{email_id}")
def delete_scan_endpoint(email_id: int, current_user=Depends(get_current_user)):
    deleted = delete_scan(email_id, current_user["user_id"])
    if not deleted:
        raise HTTPException(404, "Scan not found or not yours")
    return {"message": "Scan deleted"}


@app.delete("/account")
def delete_account_endpoint(current_user=Depends(get_current_user)):
    delete_account(current_user["user_id"])
    return {"message": "Account deleted"}


@app.get("/audit-log")
def audit_log(
    user_id: int = None, action: str = None, current_user=Depends(get_current_user)
):

    if current_user["role"] != "admin":
        raise HTTPException(401, "Users cant access the audit logs")

    return get_audit_log(user_id=user_id, action=action)


@app.post("/mfa/verify-code")
def verify_code_only(
    payload: MfaVerifyCodeRequest, current_user=Depends(get_current_user)
):
    """
    Verifies a TOTP code without side effects. Used for
    re-authentication (e.g. confirming destructive actions).
    """
    secret = get_totp_secret(current_user["user_id"])
    if not secret or not verify_totp(secret, payload.code):
        raise HTTPException(401, "Invalid code")
    return {"valid": True}


@app.get("/app_health")
def app_health():
    error_dict = {}
    if tfidf_vectorizer is None:
        error_dict["tfidf"] = "error"

    if ngram_vectorizer is None:
        error_dict["ngram"] = "error"

    db_check = health_check()
    if not db_check:
        error_dict["db"] = "error"

    if not error_dict:
        return {"health": "ok"}

    else:
        raise HTTPException(500, f"There's an error with {error_dict.values()}")
