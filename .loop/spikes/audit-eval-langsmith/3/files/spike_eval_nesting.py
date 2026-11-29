# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "langsmith[otel]==0.16.2",
#   "pydantic-ai-slim[openai]==2.57.0",
#   "opentelemetry-exporter-otlp",
#   "opentelemetry-proto",
# ]
# ///
"""Under langsmith 0.16.2 aevaluate(), where do a PydanticAI agent's OTel spans go?

Starts a fake LangSmith HTTP server (canned JSON for the REST calls aevaluate
makes, records every request, parses OTLP exports at /otel/v1/traces), then
runs one aevaluate() target per variant, each in its own process because
configure() sets the global tracer provider once:

  agent    : start_tracing as in action/agent.py (agent env vars, configure())
  project  : no agent vars, configure(project_name=EXPERIMENT)
  hybrid   : project + LANGSMITH_TRACING_MODE=hybrid (SDK's own OTel interop)
  context  : project + the target runs the agent inside the target run's
             OTel context (the same NonRecordingSpan run_helpers builds)

For each it prints the target run's ids, the invoke_agent span's trace id and
parent span id, and the destination headers of the OTLP export. The target
run is the experiment row's root run, so its id is also its trace id.

Exit 0 when some variant exports invoke_agent with the target run's trace id,
a parent span id equal to the SDK's OTel span id for the target run (first 8
bytes of its UUID, which run_helpers and the hybrid exporter both use), and a
Langsmith-Project header naming the experiment with no agent headers.
"""

import json
import os
import subprocess
import sys
import threading
import uuid

EXPERIMENT = "spike-exp"
DATASET_ID = "11111111-1111-4111-8111-111111111111"
EXAMPLE_ID = "22222222-2222-4222-8222-222222222222"
SESSION_ID = "33333333-3333-4333-8333-333333333333"
TENANT = "44444444-4444-4444-8444-444444444444"
NOW = "2026-11-29T00:00:00+00:00"


def serve(log_path: str) -> str:
    import http.server

    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
        ExportTraceServiceRequest,
    )

    dataset = {
        "id": DATASET_ID, "name": "spike-ds", "created_at": NOW, "modified_at": NOW,
        "tenant_id": TENANT, "data_type": "kv", "example_count": 1,
    }
    example = {
        "id": EXAMPLE_ID, "dataset_id": DATASET_ID, "inputs": {"q": "read"},
        "outputs": {"a": "x"}, "created_at": NOW, "modified_at": NOW, "metadata": {},
    }
    session = {
        "id": SESSION_ID, "name": EXPERIMENT, "start_time": NOW, "tenant_id": TENANT,
        "reference_dataset_id": DATASET_ID, "extra": {}, "metadata": {},
    }

    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _reply(self, body) -> None:
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _record(self, method: str, extra=None) -> bytes:
            if self.headers.get("Transfer-Encoding", "").lower() == "chunked":
                body = b""
                while True:
                    size = int(self.rfile.readline().strip() or b"0", 16)
                    if size == 0:
                        self.rfile.readline()
                        break
                    body += self.rfile.read(size)
                    self.rfile.readline()
            else:
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n) if n else b""
            entry = {"method": method, "path": self.path,
                     "headers": {k.lower(): v for k, v in self.headers.items()}}
            if extra:
                entry.update(extra(body))
            with open(log_path, "a") as f:
                f.write(json.dumps(entry) + "\n")
            return body

        def do_GET(self) -> None:
            self._record("GET")
            p = self.path.split("?")[0].rstrip("/")
            if p.endswith("/info"):
                return self._reply({"version": "0.18.0", "instance_flags": {},
                                    "batch_ingest_config": {"use_multipart_endpoint": True, "scale_up_qsize_trigger": 1000, "scale_up_nthreads_limit": 16, "scale_down_nempty_trigger": 4, "size_limit": 100, "size_limit_bytes": 20971520}})
            if p.endswith("/datasets"):
                return self._reply([dataset])
            if p.startswith("/datasets/"):
                return self._reply(dataset)
            if p.endswith("/examples"):
                return self._reply([example])
            if p.endswith("/sessions"):
                return self._reply([session])
            if p.startswith("/sessions/"):
                return self._reply(session)
            return self._reply({})

        def do_POST(self) -> None:
            if self.path.startswith("/otel/"):
                def parse(body: bytes) -> dict:
                    req = ExportTraceServiceRequest.FromString(body)
                    spans = [
                        {"name": s.name, "trace_id": s.trace_id.hex(),
                         "span_id": s.span_id.hex(), "parent": s.parent_span_id.hex(),
                         "attrs": {a.key: a.value.string_value for a in s.attributes
                                   if a.key.startswith("langsmith.")}}
                        for r in req.resource_spans for sc in r.scope_spans for s in sc.spans
                    ]
                    return {"spans": spans}
                body_entry = self._record("POST", parse)
                return self._reply({})
            self._record("POST")
            p = self.path.split("?")[0].rstrip("/")
            if p.endswith("/sessions"):
                return self._reply(session)
            return self._reply({})

        def do_PATCH(self) -> None:
            self._record("PATCH")
            return self._reply(session)

        def log_message(self, *a) -> None:
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_port}"


def child(variant: str, ids_path: str) -> None:
    """Run one aevaluate() experiment with the agent traced as `variant` says."""
    import asyncio

    from langsmith.integrations.otel import configure
    from opentelemetry import trace
    from pydantic_ai import Agent
    from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart
    from pydantic_ai.models.function import FunctionModel

    ok = configure() if variant == "agent" else configure(project_name=EXPERIMENT)
    print(f"{variant}: configure() -> {ok}", file=sys.stderr)
    Agent.instrument_all()

    import langsmith
    from langsmith import run_helpers as rh
    from langsmith import schemas
    from langsmith.evaluation import aevaluate

    def model_fn(messages, info):
        if len(messages) == 1:
            return ModelResponse(parts=[ToolCallPart("read_file", {"path": "README.md"})])
        return ModelResponse(parts=[TextPart("done")])

    agent = Agent(FunctionModel(model_fn), name="reread")

    @agent.tool_plain
    def read_file(path: str) -> str:
        """Read a file."""
        return "hello"

    async def target(inputs: dict) -> dict:
        run = rh.get_current_run_tree()
        with open(ids_path, "w") as f:
            json.dump({"id": str(run.id), "trace_id": str(run.trace_id),
                       "session_name": run.session_name,
                       "reference_example_id": str(run.reference_example_id)}, f)
        if variant == "context":
            from opentelemetry.trace import (NonRecordingSpan, SpanContext,
                                             TraceFlags, use_span)
            ctx = SpanContext(trace_id=int(run.trace_id.hex, 16),
                              span_id=int(run.id.bytes[:8].hex(), 16),
                              is_remote=False, trace_flags=TraceFlags(TraceFlags.SAMPLED))
            with use_span(NonRecordingSpan(ctx)):
                result = await agent.run(inputs["q"])
        else:
            result = await agent.run(inputs["q"])
        return {"a": result.output}

    example = schemas.Example(
        id=uuid.UUID(EXAMPLE_ID), dataset_id=uuid.UUID(DATASET_ID),
        inputs={"q": "read"}, outputs={"a": "x"}, created_at=NOW, modified_at=NOW,
    )
    client = langsmith.Client()
    print(f"{variant}: client tracing mode {client._tracing_mode}", file=sys.stderr)

    async def main():
        await aevaluate(target, data=[example], experiment=EXPERIMENT, client=client,
                        max_concurrency=1)

    asyncio.run(main())
    client.flush()
    trace.get_tracer_provider().shutdown()


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "child":
        child(sys.argv[2], sys.argv[3])
        return 0
    scratch = os.environ.get("TMPDIR", "/tmp")
    good = []
    for variant in ("agent", "project", "hybrid", "context"):
        log = os.path.join(scratch, f"spike-{variant}-{uuid.uuid4().hex}.jsonl")
        ids_path = log + ".ids"
        url = serve(log)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("LANGSMITH_", "OTEL_"))}
        env.update(LANGSMITH_ENDPOINT=url, LANGSMITH_API_KEY="fake", LANGSMITH_TRACING="true")
        if variant == "agent":
            env.update(LANGSMITH_AGENT_ID="kmctl", LANGSMITH_AGENT_ENVIRONMENT="local")
        if variant == "hybrid":
            env.update(LANGSMITH_TRACING_MODE="hybrid")
        proc = subprocess.run([sys.executable, __file__, "child", variant, ids_path],
                              env=env, capture_output=True, text=True, timeout=120)
        print(f"=== {variant}: exit {proc.returncode}")
        err = [l for l in proc.stderr.splitlines() if l.strip()]
        print("\n".join("  stderr: " + l for l in err[-8:]))
        entries = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
        rest = sorted({f"{e['method']} {e['path'].split('?')[0]}" for e in entries
                       if not e["path"].startswith("/otel/")})
        print(f"  REST calls: {rest}")
        if not os.path.exists(ids_path):
            print("  target never ran")
            continue
        ids = json.load(open(ids_path))
        run_id = uuid.UUID(ids["id"])
        print(f"  target run: id {run_id} trace {ids['trace_id']} "
              f"session {ids['session_name']} example {ids['reference_example_id']}")
        otel = [e for e in entries if e["path"].startswith("/otel/")]
        if not otel:
            print("  OTLP: nothing exported")
            continue
        for e in otel:
            h = {k: v for k, v in e["headers"].items() if k.startswith("langsmith-")}
            print(f"  OTLP POST {e['path']} destination headers {h}")
            for s in e["spans"]:
                print(f"    span {s['name']!r} trace {s['trace_id']} id {s['span_id']} "
                      f"parent {s['parent'] or '-'} {s['attrs'] or ''}")
        inv = [s for e in otel for s in e["spans"] if s["name"].startswith("invoke_agent")]
        heads = [e["headers"] for e in otel]
        if not inv:
            print("  no invoke_agent span")
            continue
        s = inv[0]
        same_trace = s["trace_id"] == uuid.UUID(ids["trace_id"]).hex
        parent_prefix = s["parent"] == run_id.bytes[:8].hex()
        parent_ingest = bool(s["parent"]) and uuid.UUID(
            bytes=bytes.fromhex(s["parent"]).rjust(16, b"\0")) == run_id
        project_hdr = all(h.get("langsmith-project") == EXPERIMENT
                          and "langsmith-agent-id" not in h for h in heads)
        print(f"  invoke_agent: same trace {same_trace}; parent = first 8 bytes of run id "
              f"{parent_prefix}; parent maps to run id by zero-pad ingest rule {parent_ingest}; "
              f"exported to experiment project only {project_hdr}")
        if same_trace and parent_prefix and project_hdr:
            good.append(variant)
    print(f"variants that point the agent span at the row run: {good or 'none'}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
