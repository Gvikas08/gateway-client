# import json
# import uuid
# import httpx
#
#
# def iter_sse_json(stream: httpx.Response):
#     """
#     Yields parsed JSON objects from SSE 'data:' lines.
#     """
#     stream.raise_for_status()
#     for line in stream.iter_lines():
#         if not line:
#             continue
#         if line.startswith("data:"):
#             payload = line.removeprefix("data:").strip()
#             if payload in ("[DONE]", "DONE"):
#                 return
#             yield json.loads(payload)
#
#
# def mcp_rpc(method: str, params=None, session_id=None):
#     url = "https://poet.qa-lumen.xeninc.us/mcp/jira-api-170320261230_v1.1.0/user_management"
#
#     req = {
#         "jsonrpc": "2.0",
#         "id": str(uuid.uuid4()),
#         "method": method,
#     }
#
#     if params is not None:
#         req["params"] = params
#
#     headers = {
#         "Accept": "application/json, text/event-stream",
#         "Content-Type": "application/json",
#     }
#     # if method == "tools/call":
#     #     headers["Authorization"] = "Basic cG9vamFnQGJhY2tmbGlwdC5jb206QVRBVFQzeEZmR0YwdFREU1hLYm53Q2phNUhfWkpTZENDeTZsc2JybXhsVXBxMnJsM3BYR3ZkbGhra1RFNmNVT3BTT1dXcFgzWjNjRnQxS3dDUGN5QW4tVWRCZ3pSMFVWMFRKU0dHbzM2NzlaMGFURHQxdnFZMGF2TS1lMF9Rb0xrd3lHRmlBdVplUE1FalBuenc0OFpfZldfS1cyQU1MV3RrUTJReVU2MzJwcm9LZUZiako3Ql9FPUY5MzcyQ0Ez"
#
#
#     if session_id:
#         headers["mcp-session-id"] = session_id  # common header name used by MCP streamable-http
#
#     with httpx.Client(timeout=None) as client:
#         with client.stream("POST", url, headers=headers, content=json.dumps(req)) as resp:
#             # keep/learn session id if server returns it
#             returned_session = resp.headers.get("mcp-session-id") or session_id
#             messages = list(iter_sse_json(resp))
#             return returned_session, messages
#
#
# if __name__ == "__main__":
#     # 1) Initialize (recommended once per session)
#     session, init_msgs = mcp_rpc(
#         "initialize",
#         params={
#             "protocolVersion": "2024-11-05",
#             "clientInfo": {"name": "python-httpx", "version": "0.1"},
#             "capabilities": {},
#         },
#     )
#
#     print("session:", session)
#     print("initialize:", init_msgs)
#
#     # 2) List tools
#     session, tools_msgs = mcp_rpc("tools/list",params={"cursor": None}, session_id=session)
#     print("tools/list:", tools_msgs)
#
#     # # 3) Call a tool (example)
#     # session, call_msgs = mcp_rpc(
#     #     "tools/call",
#     #     params={"name": "get_current_user", "arguments": {}},
#     #     session_id=session,
#     # )
#
#     # print("tools/call:", call_msgs)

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


def mcp_rpc(method: str, params=None, session_id=None):
    url = "https://poet.qa-lumen.xeninc.us/mcp/jira-api-170320261230_v1.1.0/user_management"

    req = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": method,
    }

    if params is not None:
        req["params"] = params

    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }

    if session_id:
        headers["mcp-session-id"] = "a6cb08b20a2b4f3fbfded19ba0da265c"  # common header name used by MCP streamable-http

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