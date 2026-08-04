from urllib.parse import urlparse
import math
example_link = "http://paypal.com@malicious-site.com/login"

def extract_domain(url: str) -> str:

    parsed = urlparse(url)
    domain = parsed.netloc

    return domain



def link_enthropy_calc(link: str) -> float:

    dom = extract_domain(link)

    char_list = list(char for char in dom if char != ".")

    unique_char = set(char_list)

    final_entropy = 0

    for char in unique_char:
        p = char_list.count(char) / len(char_list)
        final_entropy += p * math.log2(p)


    return -final_entropy

def calculate_link_entropy(links: list[str]) -> float:

    if not links:
        return 0.0

    entropies = [link_enthropy_calc(link) for link in links]

    return sum(entropies) / len(entropies)




