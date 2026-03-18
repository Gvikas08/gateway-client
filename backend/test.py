# import requests
# import json
#
# MCP_URL = "https://poet.qa-lumen.xeninc.us/mcp/jira-api-170320261230_v1.1.0/user_management"
#
# HEADERS = {
#     "Content-Type": "application/json",
#     "Accept": "application/json, text/event-stream"
# }
#
#
# def parse_mcp_response(response):
#     content_type = response.headers.get("Content-Type", "")
#
#     print('content-type:', content_type)
#
#     # Case 1: Normal JSON response
#     if "application/json" in content_type:
#         return response.json()
#
#     # Case 2: SSE (streaming response)
#     elif "text/event-stream" in content_type:
#         for line in response.iter_lines():
#             if line:
#                 decoded = line.decode("utf-8")
#
#                 # Look for data lines
#                 if decoded.startswith("data:"):
#                     json_str = decoded.replace("data:", "").strip()
#                     return json.loads(json_str)
#
#     # Unknown response
#     else:
#         raise Exception(f"Unsupported Content-Type: {content_type}")
#
#
# def initialize_session():
#     payload = {
#         "jsonrpc": "2.0",
#         "id": "init",
#         "method": "initialize",
#         "params": {
#             "client_name": "python-client"
#         }
#     }
#
#     response = requests.post(MCP_URL, json=payload, headers=HEADERS, stream=True)
#     result = parse_mcp_response(response)
#
#     print("\nINIT RESPONSE:\n", result)
#
#     # Try extracting session_id (depends on server structure)
#     session_id = None
#
#     if "session_id" in result:
#         session_id = result["session_id"]
#     elif "result" in result and "session_id" in result["result"]:
#         session_id = result["result"]["session_id"]
#
#     return session_id
#
#
# def list_tools(session_id):
#     payload = {
#         "jsonrpc": "2.0",
#         "id": "tools",
#         "method": "list_tools",
#         "params": {}
#     }
#
#     # Some servers expect session_id in payload
#     if session_id:
#         payload["session_id"] = session_id
#
#     response = requests.post(MCP_URL, json=payload, headers=HEADERS, stream=True)
#     result = parse_mcp_response(response)
#
#     print("\nTOOLS RESPONSE:\n", result)
#
#
# if __name__ == "__main__":
#     session_id = initialize_session()
#
#     print("\nSESSION ID:", session_id)
#
#     list_tools(session_id)

import json
import uuid
import httpx


def iter_sse_json(stream: httpx.Response):
    """
    Yields parsed JSON objects from SSE 'data:' lines.
    """
    stream.raise_for_status()
    for line in stream.iter_lines():
        if not line:
            continue
        if line.startswith("data:"):
            payload = line.removeprefix("data:").strip()
            if payload in ("[DONE]", "DONE"):
                return
            yield json.loads(payload)


def mcp_rpc( method: str, params=None, session_id=None):
    url = "https://poet.qa-lumen.xeninc.us/mcp/jira-api-170320261230_v1.1.0/user_management"

    req = {"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": method}
    if params is not None:
        req["params"] = params
    print("REQ:",req)


    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }
    if session_id:
        headers["mcp-session-id"] = session_id  # common header name used by MCP streamable-htt
    with httpx.Client(timeout=None) as client:
        with client.stream("POST", url, headers=headers, content=json.dumps(req)) as resp:
            # keep/learn session id if server returns it
            returned_session = resp.headers.get("mcp-session-id") or session_id

            messages = list(iter_sse_json(resp))
            return returned_session, messages


if __name__ == "__main__":

    # 1) Initialize (recommended once per session)
    session, init_msgs = mcp_rpc(

        "initialize",
        params={
            "protocolVersion": "2024-11-05",
            "clientInfo": {"name": "python-httpx", "version": "0.1"},
            "capabilities": {},
        },
    )
    print("session:", session)
    print("initialize:", init_msgs)

    # 2) List tools
    session, tools_msgs = mcp_rpc("tools/list", session_id=session)
    print("tools/list:", tools_msgs)

    # 3) Call a tool (example)
    session, call_msgs = mcp_rpc(

        "tools/call",
        params={"name": "some_tool_name", "arguments": {"foo": "bar"}},
        session_id=session,

    )
    print("tools/call:", call_msgs)