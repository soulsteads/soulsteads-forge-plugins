"""GitHub App authentication and bounded, same-origin GitHub REST reads."""
import base64
import http.client
import json
import subprocess
import time


class Refused(Exception):
    """Only fixed, non-sensitive diagnostics may reach Forge."""


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def app_jwt(app_id, pem):
    now = int(time.time())
    claims = {"iat": now - 60, "exp": now + 540, "iss": str(app_id)}
    message = encode(b'{"alg":"RS256","typ":"JWT"}') + b"." + encode(json.dumps(claims).encode())
    sig = subprocess.run(["openssl", "dgst", "-sha256", "-sign", pem], input=message,
                         capture_output=True, check=True, timeout=5).stdout
    return (message + b"." + encode(sig)).decode()


def request(token, path, body=None):
    conn = http.client.HTTPSConnection("api.github.com", timeout=15)
    try:
        headers = {"Authorization": "Bearer " + token, "User-Agent": "forge-pr-reviewer",
                   "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        conn.request("GET" if body is None else "POST", path,
                     None if body is None else json.dumps(body), headers)
        response = conn.getresponse()
        require(response.status in (200, 201), f"GitHub HTTP {response.status}")
        data = response.read(8_000_001)
        require(len(data) <= 8_000_000, "GitHub response too large")
        return json.loads(data)
    finally:
        conn.close()


class GitHub:
    def __init__(self, jwt, repo):
        self.repo = repo
        self.prefix = "/repos/" + repo
        installation = request(jwt, self.prefix + "/installation")
        require(installation["account"]["login"].lower() == repo.split("/")[0].lower(),
                "installation owner mismatch")
        self.bot = installation["app_slug"] + "[bot]"
        grant = request(jwt, f"/app/installations/{int(installation['id'])}/access_tokens", {
            "repositories": [repo.split("/")[1]],
            "permissions": {"contents": "read", "pull_requests": "read"},
        })
        self.token = grant["token"]

    def api(self, path):
        return request(self.token, self.prefix + path)

    def pages(self, path):
        sep = "&" if "?" in path else "?"
        for page in range(1, 12):
            items = self.api(f"{path}{sep}per_page=100&page={page}")
            require(isinstance(items, list), "invalid GitHub list")
            if page == 11:
                require(not items, "more than 1000 GitHub records")
            yield from items
            if len(items) < 100:
                return
