import pyotp
import qrcode


def generate_totp_secret() -> str:
    """
    Generates a new random secret key for TOTP, to be stored
    for this user and used to generate/verify their 6-digit codes.
    """
    return pyotp.random_base32()


   


def get_totp_uri(secret: str, username: str) -> str:
    """
    Builds the provisioning URI for this secret, which gets turned
    into a QR code for the user to scan with their authenticator app.
    """

    return pyotp.totp.TOTP(secret).provisioning_uri(name=username, issuer_name="Phishn't")
    



def verify_totp(secret: str, code: str) -> bool:
    """
    Checks a 6-digit code against the secret. Returns True if valid.
    """
    totp = pyotp.totp.TOTP(secret)
    return totp.verify(code)


def generate_qr(url: str):
    
    qr = qrcode.QRCode(
    version=1,
    error_correction=qrcode.constants.ERROR_CORRECT_L,
    box_size=10,
    border=4,
    )   

    qr.add_data(url)
    qr.make(fit=True)

    return qr.make_image(fill_color="black", back_color="white")





if __name__ == "__main__":
    print(generate_qr(get_totp_uri(generate_totp_secret(), "ivan")))