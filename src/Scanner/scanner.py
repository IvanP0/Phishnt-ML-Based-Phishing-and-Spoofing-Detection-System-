import sys
import json
from playwright.sync_api import sync_playwright
import base64
from urllib.parse import urlparse, urljoin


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

        # ______Phish login page Check_______#

        harvesting_result = check_credential_harvesting(page)

        if (
            sum(
                v is True
                for v in [
                    harvesting_result["has_password_field"],
                    harvesting_result["has_username_field"],
                    harvesting_result["action_domain_mismatch"],
                ]
            )
            == 3
        ):
            sus_flags.append(
                f"Login page detected with form submitting to a different domain: "
                f"page is {harvesting_result['page_domain']}, form submits to {harvesting_result['action_domain']}"
            )

        browser.close()

        # ___________________________________________#
        # sus_domain calc#

    unique_domains = len(set(extract_domain(r) for r in request_made))
    flagged_urls = [
        r for r in request_made if r.lower().endswith(suspicious_extensions)
    ]

    if downloads:
        sus_flags.append(f"Unexpected file download(s): {downloads}")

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


def check_credential_harvesting(page) -> dict:
    result = {
        "has_password_field": False,
        "has_username_field": False,
        "action_domain_mismatch": False,
    }

    page_domain = urlparse(page.url).netloc
    action_domain = None

    if page.locator('input[type="password"]').count() > 0:
        result["has_password_field"] = True

    username_placeholder_count = (
        page.get_by_placeholder("email", exact=False).count()
        + page.get_by_placeholder("username", exact=False).count()
        + page.get_by_placeholder("login", exact=False).count()
    )
    if username_placeholder_count > 0:
        result["has_username_field"] = True

    if result["has_password_field"] and result["has_username_field"]:
        form = page.locator("form").first
        if form.count() > 0:
            action = form.get_attribute("action") or ""
            action_url = urljoin(page.url, action)
            action_domain = urlparse(action_url).netloc
            result["action_domain_mismatch"] = action_domain != page_domain

    return {**result, "page_domain": page_domain, "action_domain": action_domain}


if __name__ == "__main__":
    url = sys.argv[1]
    result = scan_url(url)
    print(json.dumps(result))
