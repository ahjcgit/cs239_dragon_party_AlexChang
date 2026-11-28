"""Carry the container's next model decision over a private socket to codex exec.

The host returns data only. The original course coding CLI dispatches tool calls
inside the original Docker stage, with its original read-only and writable mounts.
"""
import json
import os
from pathlib import Path
import socketserver
import threading
from http.server import BaseHTTPRequestHandler
from uuid import uuid4

from codex_transport import infer, MODEL

PROMPT = """Act as the inference engine for the supplied coding conversation. The actual
coding client, filesystem and tools live in an isolated container. To inspect,
edit or test its files, return one of the tools in its tools array using the supplied
schema. For a function call, data must be the JSON-encoded argument object. For a
custom tool, data must be its exact raw input. Use the fully qualified name for a tool inside a namespace, such as functions.exec. Use only tool names actually listed.
The client will supply the real tool result on your next turn. Use only container file and command tools for the requested porting stage. Do not delegate to other agents. Group independent source reads or edits where useful. Never claim to have
run a tool or edited a file without that observation. Respond with a final message
only when the stage is complete or genuinely blocked. For message, data is the text
and name is empty. Follow the supplied coding instructions, including stage scope.
The outer Codex CLI exists only to choose the next response. Use none of its tools.
"""
SCHEMA = {"type": "object", "additionalProperties": False,
          "properties": {"kind": {"type": "string", "enum": ["message", "function_call", "custom_tool_call"]},
                         "name": {"type": "string"}, "data": {"type": "string"}},
          "required": ["kind", "name", "data"]}


def output_item(decision, tools):
    kind, name, data = (decision[k] for k in ("kind", "name", "data"))
    item_id = "item_" + uuid4().hex
    if kind == "message":
        return dict(id=item_id, type="message", role="assistant", status="completed",
                    content=[dict(type="output_text", text=data, annotations=[])])
    expected = {"function_call": "function", "custom_tool_call": "custom"}[kind]
    available = {}
    for tool in tools:
        if tool.get("type") == "namespace":
            for child in tool["tools"]:
                available[tool["name"] + "." + child["name"]] = (tool["name"], child)
        elif tool.get("name"):
            available[tool["name"]] = (None, tool)
    if name not in available or available[name][1]["type"] != expected:
        raise ValueError(f"Unknown tool {kind}/{name}; offered {list(available)}")
    namespace, tool = available[name]
    item = dict(id=item_id, type=kind, name=tool["name"], call_id="call_" + uuid4().hex, status="completed")
    if namespace:
        item["namespace"] = namespace
    if kind == "function_call":
        if not isinstance(json.loads(data), dict):
            raise ValueError("Function arguments must be a JSON object")
        item["arguments"] = data
    else:
        item["input"] = data
    return item


class CliProxy:
    def __init__(self, directory, connection, *, protocol, record=None):
        if protocol != "responses" or connection["modelId"] != MODEL:
            raise ValueError("Unsupported CLI transport")
        previous_id = None
        previous_history = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_POST(self):
                nonlocal previous_id, previous_history
                if self.path != "/v1/responses":
                    self.send_error(404)
                    return
                try:
                    size = int(self.headers.get("Content-Length", 0))
                    if not 0 < size <= 8_000_000:
                        raise ValueError("Invalid coding request length")
                    request = json.loads(self.rfile.read(size))
                    if request["model"] != MODEL or not isinstance(request["input"], list):
                        raise ValueError("Invalid coding request")
                    history = request["input"]
                    if request.get("previous_response_id"):
                        if request["previous_response_id"] != previous_id:
                            raise ValueError("Unrecognized continuation")
                        history = previous_history + history
                    tools = list(request.get("tools", []))
                    for part in history:
                        if part.get("type") == "additional_tools":
                            tools.extend(part["tools"])
                    contents = {"instructions": request.get("instructions"), "tools": tools,
                                "input": [p for p in history if p.get("type") != "additional_tools"]}
                    prompt = PROMPT + "\n" + json.dumps(contents, ensure_ascii=False)
                    answer, usage = infer(prompt, SCHEMA)
                    item = output_item(json.loads(answer), tools)
                except Exception as e:
                    print("Codex CLI coding transport error:", type(e).__name__, str(e)[:260], flush=True)
                    self.send_error(502, "CLI model decision failed")
                    return
                previous_id = "resp_" + uuid4().hex
                previous_history = [*history, item]
                print("Codex CLI container decision:", item.get("name", item["type"]),
                      "tokens", usage["input_tokens"], usage["output_tokens"], flush=True)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Connection", "close")
                self.end_headers()
                sequence = 0

                def event(kind, **fields):
                    nonlocal sequence
                    encoded = json.dumps(dict(type=kind, sequence_number=sequence, **fields))
                    sequence += 1
                    self.wfile.write(f"event: {kind}\ndata: {encoded}\n\n".encode())

                response = dict(id=previous_id, object="response", model=MODEL)
                event("response.created", response=dict(response, status="in_progress", output=[]))
                event("response.output_item.added", output_index=0, item=dict(item, status="in_progress"))
                event("response.output_item.done", output_index=0, item=item)
                event("response.completed", response=dict(response, status="completed", output=[item],
                      usage=dict(input_tokens=usage["input_tokens"], output_tokens=usage["output_tokens"],
                                 total_tokens=usage["input_tokens"] + usage["output_tokens"])))
                self.wfile.flush()

        # One coding session owns this socket and its continuation history.
        self.path = Path(directory) / "api.sock"
        self.server = socketserver.UnixStreamServer(str(self.path), Handler)
        os.chmod(self.path, 0o600)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_exc):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.path.unlink(missing_ok=True)
