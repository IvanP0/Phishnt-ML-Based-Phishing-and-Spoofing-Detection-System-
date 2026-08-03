import re
from bs4 import BeautifulSoup
sample_email = {
    "sender": "security@paypa1-verify.com",
    "recipient": "victim@example.com",
    "timestamp": "2026-07-31T10:00:00",
    "subject": "Urgent: Verify your account now",
    "body": """
        <html>
            <body>
                <p>Dear user,</p>
                <p>We detected <b>unusual activity</b> on your account.
                Click <a href="http://paypa1-verify-secure.com/login">here</a>
                to verify your identity immediately or your account will be suspended.</p>
            </body>
        </html>
    """
}

def extract_links(raw_body: str) -> list[str]:

    links = []

    # --- Step 1: HTML <a href> extraction ---
    soup = BeautifulSoup(raw_body, "html.parser")
    for link in soup.find_all('a'):
        extracted_link = link.get('href')
        if extracted_link:
            links.append(extracted_link)

    # --- Step 2: Bare URL regex extraction ---
    link_raw = re.findall(r'https?://[^\S"<>]+' , raw_body)
    link_raw = [link.rstrip('.,;') for link in link_raw]
    links += link_raw 

    # --- Step 3: Deduplicate, preserve order ---
    links = list(dict.fromkeys(links))

    return links

result = extract_links(sample_email["body"])
print(result)