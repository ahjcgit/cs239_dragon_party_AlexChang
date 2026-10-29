"""Adapted from AgentDesk's stdlib OpenAI-compatible adapter; no helpdesk import dependency."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

class BackendError(Exception):
    pass

class LLMBackend:
    kind = "llm"

    def __init__(self, base_url, model, api_key="", timeout=30, retries=1, max_tokens=512, transport=None, temperature=0, no_thinking=False,api_format='chat'):
        if api_format not in ('chat','responses'):raise ValueError('Invalid API format')
        self.api_format=api_format
        self.path='/responses' if api_format=='responses' else '/chat/completions'
        parsed = urllib.parse.urlsplit(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Endpoint must be an http(s) base URL without credentials, query, or fragment")
        if not model:
            raise ValueError("An explicit model name is required for LLM runs")
        if timeout <= 0 or retries < 0 or max_tokens < 1:
            raise ValueError("Invalid inference limits")
        self.base_url, self.model, self.api_key = base_url.rstrip("/"), model, api_key
        self.timeout, self.retries, self.max_tokens = timeout, retries, max_tokens
        self.transport = transport or self.http_transport
        self.trace = None
        self.temperature = temperature
        self.no_thinking = no_thinking

    def http_transport(self, payload):
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        request = urllib.request.Request(self.base_url + self.path, data=json.dumps(payload).encode(), headers=headers, method="POST")
        # Do not forward credentials across redirects.
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, hdrs, newurl):
                return None
        with urllib.request.build_opener(NoRedirect).open(request, timeout=self.timeout) as response:
            data = response.read(4_000_001)
            if len(data) > 4_000_000:
                raise BackendError("Provider response exceeds 4 MB")
            return data.decode("utf-8")

    def complete(self, agent_id, history):
        payload = {"model": self.model, "messages": history, "temperature": self.temperature,
                   "max_tokens": self.max_tokens, "stream": False}
        if self.no_thinking:payload["chat_template_kwargs"]={"enable_thinking":False}
        if self.api_format=='responses':
            # No hosted tools or Codex filesystem/shell capabilities are enabled.
            inputs=[]
            for message in history:
                item=dict(message)
                if item['role']=='assistant':
                    item={'type':'message','role':'assistant','phase':'final_answer',
                          'content':[{'type':'output_text','text':item['content']}]}
                inputs.append(item)
            payload={'model':self.model,'input':inputs,'max_output_tokens':self.max_tokens,
                     'reasoning':{'effort':'low'},'store':False,'tools':[]}
        for attempt in range(self.retries + 1):
            self.trace.emit("llm_request", {"attempt": attempt + 1, "endpoint": self.base_url + self.path,
                                            "body": payload}, agent_id)
            start = time.monotonic()
            try:
                raw = self.transport(payload)
                latency = round((time.monotonic() - start) * 1000, 3)
                self.trace.emit("llm_response", {"attempt": attempt + 1, "raw": raw, "latency_ms": latency}, agent_id)
                response = json.loads(raw) if isinstance(raw, str) else raw
                if self.api_format=='responses':
                    if response.get('status')!='completed':raise ValueError('Incomplete Responses output')
                    content=''.join(part['text'] for item in response.get('output',[]) if item.get('type')=='message'
                                    for part in item.get('content',[]) if part.get('type')=='output_text')
                    if not content:raise ValueError('No Responses text')
                else:content = response["choices"][0]["message"]["content"]
                if not isinstance(content, str):
                    raise ValueError("Provider returned no text content")
                usage = response.get("usage")
                self.trace.emit("llm_usage", {"usage": usage, "latency_ms": latency}, agent_id)
                return {"content": content, "raw": response, "usage": usage, "latency_ms": latency}
            except (OSError, ValueError, KeyError, IndexError, TypeError, BackendError) as exc:
                # HTTP response bodies and request headers are not included in errors.
                self.trace.emit("error", {"stage": "llm", "attempt": attempt + 1,
                                          "error": type(exc).__name__, "message": str(exc),
                                          "latency_ms": round((time.monotonic() - start) * 1000, 3)}, agent_id)
                if attempt == self.retries:
                    raise BackendError("LLM endpoint failed; see trace for bounded attempts") from exc
                self.trace.emit("retry", {"stage": "llm", "next_attempt": attempt + 2}, agent_id)
