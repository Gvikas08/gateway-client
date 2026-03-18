import json
import uuid
import httpx


def iter_sse_json(resp: httpx.Response):
    resp.raise_for_status()
    for line in resp.iter_lines():
        if not line:
            continue
        if line.startswith("data:"):
            yield json.loads(line.removeprefix("data:").strip())


class McpSession:
    def __init__(self, url: str):
        self.url = url
        self.session_id = None

    def _post(self, msg: dict):
        headers = {
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
        }
        if self.session_id:
            headers["mcp-session-id"] = self.session_id

        with httpx.Client(timeout=None) as client:
            # IMPORTANT: use json= (not content=) to avoid subtle encoding issues
            with client.stream("POST", self.url, headers=headers, json=msg) as resp:
                # learn session id if server sets it
                self.session_id = resp.headers.get("mcp-session-id") or self.session_id
                return list(iter_sse_json(resp))

    def initialize(self):
        # IMPORTANT: for a NEW session, ensure we do NOT send mcp-session-id
        self.session_id = None

        msg = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "clientInfo": {"name": "python", "version": "0.1"},
                "capabilities": {},
            },
        }
        return self._post(msg)

    def notifications_initialized(self):
        # Notification: MUST NOT include "id"
        msg = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
        }
        return self._post(msg)

    def list_tools(self):
        msg = {"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": "tools/list"}
        return self._post(msg)


# example: run twice, each time with a fresh session
if __name__ == "__main__":

    url = "https://poet.qa-lumen.xeninc.us/mcp/jira-api-170320261230_v1.1.0/user_management"

    s1 = McpSession(url)
    print("init1:", s1.initialize())
    print("sid1:", s1.session_id)
    print("not1:", s1.notifications_initialized())
    print("tools1:", s1.list_tools())
 
    s2 = McpSession(url)
    print("init2:", s2.initialize())
    print("sid2:", s2.session_id)
    print("not2:", s2.notifications_initialized())
    print("tools2:", s2.list_tools())