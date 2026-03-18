# import json
# import time
# import uuid
# import httpx
#
#
# def parse_mcp_response(resp: httpx.Response):
#     resp.raise_for_status()
#     ct = (resp.headers.get("content-type") or "").lower()
#
#     # JSON response (common for errors / acks)
#     if "application/json" in ct:
#         body = resp.read()
#         if not body:
#             return []
#         return [json.loads(body.decode("utf-8", errors="replace"))]
#
#     # SSE response
#     out = []
#     for line in resp.iter_lines():
#         if not line:
#             continue
#         if line.startswith("data:"):
#             payload = line.removeprefix("data:").strip()
#             if payload:
#                 out.append(json.loads(payload))
#     return out
#
#
# class McpSession:
#     def __init__(self, url: str):
#         self.url = url
#         self.session_id: str | None = None
#
#     def _headers(self):
#         headers = {
#             "Accept": "application/json, text/event-stream",
#             "Content-Type": "application/json",
#             "mcp-protocol-version": "2024-11-05",
#         }
#         if self.session_id:
#             headers["mcp-session-id"] = self.session_id
#         return headers
#
#     def _post_once(self, msg: dict):
#         with httpx.Client(timeout=None) as client:
#             with client.stream("POST", self.url, headers=self._headers(), json=msg) as resp:
#                 # Learn/keep session id if server returns it
#                 self.session_id = resp.headers.get("mcp-session-id") or self.session_id
#
#                 events = parse_mcp_response(resp)
#
#                 # If it was a JSON-RPC error, surface it for retry logic
#                 if events and isinstance(events[0], dict) and "error" in events[0]:
#                     return events[0]
#
#                 return events
#
#     def _post(self, msg: dict, *, retries: int = 4, base_sleep_s: float = 0.15):
#         last = None
#         for attempt in range(retries + 1):
#             last = self._post_once(msg)
#
#             # Successful list of SSE events / JSON objects
#             if isinstance(last, list):
#                 return last
#
#             # JSON-RPC error object
#             err = last.get("error", {}) if isinstance(last, dict) else {}
#             code = err.get("code")
#             if code == -32602 and attempt < retries:
#                 time.sleep(base_sleep_s * (2 ** attempt))
#                 continue
#
#             raise RuntimeError(f"RPC error: {last}")
#
#         raise RuntimeError(f"RPC failed after retries: {last}")
#
#     def initialize(self):
#         # New session: do NOT send mcp-session-id
#         self.session_id = None
#         msg = {
#             "jsonrpc": "2.0",
#             "id": str(uuid.uuid4()),
#             "method": "initialize",
#             "params": {
#                 "protocolVersion": "2024-11-05",
#                 "clientInfo": {"name": "python-httpx", "version": "0.1"},
#                 "capabilities": {},
#             },
#         }
#         return self._post(msg)
#
#     def notifications_initialized(self):
#         # Notification: no "id"; send params {} for compatibility
#         msg = {
#             "jsonrpc": "2.0",
#             "method": "notifications/initialized",
#             "params": {},
#         }
#         return self._post(msg)
#
#     def list_tools(self):
#         # IMPORTANT: omit params entirely
#         msg = {
#             "jsonrpc": "2.0",
#             "id": str(uuid.uuid4()),
#             "method": "tools/list",
#         }
#         return self._post(msg)
#
#     def call_tool(self, name: str, arguments: dict | None = None):
#         msg = {
#             "jsonrpc": "2.0",
#             "id": str(uuid.uuid4()),
#             "method": "tools/call",
#             "params": {"name": name, "arguments": arguments or {}},
#         }
#         return self._post(msg)
#
#
# if __name__ == "__main__":
#     url = "https://poet.qa-lumen.xeninc.us/mcp/jira-api-170320261230_v1.1.0/user_management"
#
#
#     s1 = McpSession(url)
#     print("init1:", s1.initialize())
#     print("sid1:", s1.session_id)
#     print("initialized1:", s1.notifications_initialized())
#     print("tools1:", s1.list_tools())
#
#     s2 = McpSession(url)
#     print("init2:", s2.initialize())
#     print("sid2:", s2.session_id)
#     print("initialized2:", s2.notifications_initialized())
#     print("tools2:", s2.list_tools())

import json
import time
import uuid
import httpx

AUTH_HEADER = "Basic cG9vamFnQGJhY2tmbGlwdC5jb206QVRBVFQzeEZmR0YwdFREU1hLYm53Q2phNUhfWkpTZENDeTZsc2JybXhsVXBxMnJsM3BYR3ZkbGhra1RFNmNVT3BTT1dXcFgzWjNjRnQxS3dDUGN5QW4tVWRCZ3pSMFVWMFRKU0dHbzM2NzlaMGFURHQxdnFZMGF2TS1lMF9Rb0xrd3lHRmlBdVplUE1FalBuenc0OFpfZldfS1cyQU1MV3RrUTJReVU2MzJwcm9LZUZiako3Ql9FPUY5MzcyQ0Ez"


def parse_mcp_response(resp: httpx.Response):
    resp.raise_for_status()
    ct = (resp.headers.get("content-type") or "").lower()

    # JSON response
    if "application/json" in ct:
        body = resp.read()
        if not body:
            return []
        return [json.loads(body.decode("utf-8", errors="replace"))]

    # SSE response
    out = []
    for line in resp.iter_lines():
        if not line:
            continue
        if line.startswith("data:"):
            payload = line.removeprefix("data:").strip()
            if payload:
                out.append(json.loads(payload))
    return out


class McpSession:
    def __init__(self, url: str):
        self.url = url
        self.session_id: str | None = None

    def _headers(self):
        headers = {
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "mcp-protocol-version": "2024-11-05",
            "Authorization": AUTH_HEADER,
        }
        if self.session_id:
            headers["mcp-session-id"] = self.session_id
        return headers

    def _post_once(self, msg: dict):
        with httpx.Client(timeout=None) as client:
            with client.stream("POST", self.url, headers=self._headers(), json=msg) as resp:

                # store session
                self.session_id = resp.headers.get("mcp-session-id") or self.session_id

                events = parse_mcp_response(resp)

                # MCP error handling
                if events and isinstance(events[0], dict) and "error" in events[0]:
                    return events[0]

                return events

    def _post(self, msg: dict, retries: int = 3):
        for i in range(retries + 1):
            res = self._post_once(msg)

            if isinstance(res, list):
                return res

            err = res.get("error", {})
            if err.get("code") == -32602 and i < retries:
                time.sleep(0.2 * (2 ** i))
                continue

            raise RuntimeError(f"RPC Error: {res}")

    # -------- MCP METHODS -------- #

    def initialize(self):
        self.session_id = None

        msg = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "clientInfo": {"name": "python-client", "version": "1.0"},
                "capabilities": {},
            },
        }
        return self._post(msg)

    def notifications_initialized(self):
        msg = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
            "params": {},
        }
        return self._post(msg)

    def list_tools(self):
        msg = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "tools/list",
        }
        return self._post(msg)

    def call_tool(self, name: str, arguments: dict | None = None):
        msg = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "tools/call",
            "params": {
                "name": name,
                "arguments": arguments or {},
            },
        }
        return self._post(msg)


# -------- RUN -------- #

if __name__ == "__main__":
    # URL = "https://poet.qa-lumen.xeninc.us/mcp/jira-api-170320261230_v1.1.0/user_management"
    URL = "https://gateway.qa-lumen.xeninc.us/mcp/servers/mcp-4634582624fb"

    mcp = McpSession(URL)

    print("\n--- INITIALIZE ---")
    print(mcp.initialize())
    print("SESSION:", mcp.session_id)

    print("\n--- INITIALIZED NOTIFICATION ---")
    print(mcp.notifications_initialized())

    print("\n--- LIST TOOLS ---")
    tools = mcp.list_tools()
    print(json.dumps(tools, indent=2))

    # Extract tool names
    tool_list = tools[0]["result"]["tools"]

    print("\nAvailable tools:")
    for t in tool_list:
        print("-", t["name"])

    # -------- CALL TOOLS -------- #

    print("\n--- CALL: get_current_user ---")
    print(mcp.call_tool("get_current_user"))

    print("\n--- CALL: list_users ---")
    print(mcp.call_tool("list_users", {"maxResults": 3}))

    # ⚠️ Replace with real accountId if needed
    # print("\n--- CALL: get_user ---")
    # print(mcp.call_tool("get_user", {"accountId": "XXXX"}))