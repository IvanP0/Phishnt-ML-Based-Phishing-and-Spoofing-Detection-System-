import sys
import json
from playwright.sync_api import sync_playwright
import base64
from urllib.parse import urlparse


def extract_domain(url: str) -> str:
    try:
        parsed = urlparse(url)
        domain = parsed.netloc
        return domain
    except ValueError:
        return ""


def scan_url(url: str) -> dict:
    """
    Visits a URL in a sandboxed headless browser, records network
    requests, downloads, and takes a screenshot. Returns a dict
    with the raw data plus basic suspicious-behavior flags.
    """

    suspicious_extensions = (".exe", ".scr", ".bat", ".apk", ".jar")
    request_made = []
    response_rec = []
    downloads = []
    sus_flags = []

    # ___________________________________________#

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()

        page.on("request", lambda request: request_made.append(request.url))
        page.on("response", lambda response: response_rec.append(response.url))
        page.on(
            "download", lambda download: downloads.append(download.suggested_filename)
        )

        # ___________________________________________#

        try:
            page.goto(url, timeout=15000)
        except Exception as e:
            browser.close()
            return {"error": str(e)}

        screenshot_byte = page.screenshot()
        screenshot_b64 = base64.b64encode(screenshot_byte).decode()
        browser.close()

        # ___________________________________________#
        # sus_domain calc#

    unique_domains = len(set(extract_domain(r) for r in request_made))
    flagged_urls = [
        r for r in request_made if r.lower().endswith(suspicious_extensions)
    ]

    if downloads:
        sus_flags.append(f"Unexpected file downloaad(s): {downloads}")

    if unique_domains > 15:
        sus_flags.append(f"Contacted {unique_domains} distinct domains (high)")

    if len(request_made) > 100:
        sus_flags.append(f"{len(request_made)} total requests (unusually high)")

    if flagged_urls:
        sus_flags.append(f"Requests to executable-like files: {flagged_urls}")

    # ___________________________________________#
    return {
        "request": request_made,
        "responses": response_rec,
        "downloads": downloads,
        "suspicious_flags": sus_flags,
        "is_suspicious": len(sus_flags) > 0,
        "screenshot": screenshot_b64,
    }


if __name__ == "__main__":
    url = sys.argv[1]
    result = scan_url(url)
    print(json.dumps(result))
