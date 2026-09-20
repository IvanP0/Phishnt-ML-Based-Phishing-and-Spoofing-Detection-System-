import subprocess, json


def run_sandboxed_scan(url: str) -> dict:
    result = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--memory=512m",
            "--cpus=1",
            "phishguard-scanner",
            url,
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return {
            "error": f"Scanner failed to produce output. stderr: {result.stderr[:1000]}"
        }
