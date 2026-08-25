import subprocess, json

def run_sandboxed_scan(url: str) -> dict:
    result = subprocess.run(
        ["docker", "run", "--rm", "phishguard-scanner", url],
        capture_output=True, text=True, timeout=30
    )
    return json.loads(result.stdout)

if __name__ == "__main__":
    print(run_sandboxed_scan("https://cnn.com"))