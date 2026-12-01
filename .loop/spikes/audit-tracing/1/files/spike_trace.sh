#!/usr/bin/env bash
# Do LangSmith's OTel setup and PydanticAI's instrumentation send a run's
# spans to LANGSMITH_ENDPOINT, and flush them before the script exits?
# Starts a local HTTP receiver, runs a PydanticAI agent with the offline test
# model and one tool (the pinned pydantic-ai-slim 2.57.0, langsmith[otel],
# opentelemetry-exporter-otlp) with LANGSMITH_TRACING=true and the endpoint
# pointed at the receiver, and prints the paths and the span names received.
# Exit 0 when the receiver got an OTLP POST holding the agent run, a model
# request and the tool call.
set -euo pipefail
T=$(mktemp -d)
cat > "$T/receiver.py" <<'PY'
import http.server, json, sys
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
seen = []
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        names = []
        try:
            req = ExportTraceServiceRequest.FromString(body)
            names = [s.name for r in req.resource_spans for sc in r.scope_spans for s in sc.spans]
        except Exception as err:
            names = [f"unparsed: {err}"]
        with open(sys.argv[2], "a") as f:
            f.write(json.dumps({"path": self.path, "names": names}) + "\n")
        self.send_response(200); self.end_headers()
    def log_message(self, *a): pass
srv = http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), H)
srv.serve_forever()
PY
cat > "$T/agent.py" <<'PY'
# /// script
# requires-python = ">=3.12"
# dependencies = ["pydantic-ai-slim[openai]==2.57.0", "langsmith[otel]", "opentelemetry-exporter-otlp"]
# ///
from langsmith.integrations.otel import configure
from opentelemetry import trace
from pydantic_ai import Agent
configure(project_name="kmctl-audit")
Agent.instrument_all()
agent = Agent("test")
@agent.tool_plain
def read_file(path: str) -> str:
    """Read a file."""
    return "hello"
print(agent.run_sync("Read README.md").output)
trace.get_tracer_provider().shutdown()
PY
cat > "$T/run-receiver.py" <<'PY'
# /// script
# requires-python = ">=3.12"
# dependencies = ["opentelemetry-proto"]
# ///
import runpy, sys
sys.argv = [sys.argv[0], *sys.argv[1:]]
runpy.run_path(sys.argv[3], run_name="__main__")
PY
PORT=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
uv run --quiet --no-config --with opentelemetry-proto python "$T/receiver.py" "$PORT" "$T/got.jsonl" &
RPID=$!
trap 'kill $RPID 2>/dev/null || true' EXIT
sleep 3
LANGSMITH_TRACING=true LANGSMITH_ENDPOINT="http://127.0.0.1:$PORT" LANGSMITH_API_KEY=x \
  LANGSMITH_AGENT_ID=kmctl LANGSMITH_AGENT_ENVIRONMENT=spike \
  uv run --quiet --no-config --script "$T/agent.py" >/dev/null
sleep 1
cat "$T/got.jsonl" 2>/dev/null || echo "nothing received"
python3 - "$T/got.jsonl" <<'PY'
import json, sys, pathlib
p = pathlib.Path(sys.argv[1])
names = [n for line in (p.read_text().splitlines() if p.exists() else []) for n in json.loads(line)["names"]]
run = any("agent run" in n or n.startswith("invoke_agent") for n in names)
model = any(n.startswith("chat") for n in names)
tool = any("read_file" in n for n in names)
print(f"agent run span: {run}; model request span: {model}; tool span: {tool}")
sys.exit(0 if run and model and tool else 1)
PY
