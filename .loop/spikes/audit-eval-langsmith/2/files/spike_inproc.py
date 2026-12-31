"""Spike audit-eval-langsmith risk 2: concurrent in-process aevaluate() targets.

Two cases run at once through langsmith 0.16.2 aevaluate(max_concurrency=2).
Each target builds action/agent.py's Workspace at its own temp dir and calls
run_agent with a FunctionModel that reads marker.txt. Tracing: configure() and
Agent.instrument_all() once per process, LANGSMITH_TRACING_MODE=hybrid so the
target run is the OTel parent. A local fake LangSmith server takes every call.

Exit 0 only when: both targets overlapped in time, each tool read only its own
worktree, and every execute_tool span sits in its own case's trace with a
parent chain that reaches its own target run.
Run with argv[1] = path to action/agent.py.
"""

import asyncio
import gzip
import importlib.util
import json
import os
import sys
import tempfile
import threading
import uuid
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
    ExportTraceServiceRequest,
)

SPANS: list[dict] = []
CALLS: list[tuple[str, str]] = []
DATASET_ID = str(uuid.uuid4())


def anyvalue(v):
    kind = v.WhichOneof("value")
    return str(getattr(v, kind)) if kind else ""


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _body(self) -> bytes:
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n)
        enc = (self.headers.get("Content-Encoding") or "").lower()
        if enc == "gzip":
            raw = gzip.decompress(raw)
        elif enc == "deflate":
            raw = zlib.decompress(raw)
        elif enc == "zstd":
            raw = b""  # not parsed
        return raw

    def _send(self, obj, code=200):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        CALLS.append(("GET", self.path))
        p = self.path.split("?")[0]
        if p == "/info":
            return self._send({"version": "0.0.0", "batch_ingest_config": {}})
        if p.startswith("/datasets/"):
            return self._send(
                {
                    "id": DATASET_ID,
                    "name": "spike",
                    "created_at": "2026-11-29T00:00:00Z",
                    "modified_at": "2026-11-29T00:00:00Z",
                    "tenant_id": str(uuid.uuid4()),
                }
            )
        if p.startswith("/sessions"):
            return self._send([])
        return self._send({})

    def do_POST(self):
        body = self._body()
        CALLS.append(("POST", self.path))
        p = self.path.split("?")[0]
        if p == "/otel/v1/traces":
            msg = ExportTraceServiceRequest.FromString(body)
            for rs in msg.resource_spans:
                for ss in rs.scope_spans:
                    for s in ss.spans:
                        SPANS.append(
                            {
                                "name": s.name,
                                "trace": s.trace_id.hex(),
                                "span": s.span_id.hex(),
                                "parent": s.parent_span_id.hex(),
                                "attrs": {a.key: anyvalue(a.value) for a in s.attributes},
                            }
                        )
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if p == "/sessions":
            req = json.loads(body or b"{}")
            return self._send(
                {
                    "id": str(uuid.uuid4()),
                    "name": req.get("name", "x"),
                    "start_time": "2026-11-29T00:00:00Z",
                    "tenant_id": str(uuid.uuid4()),
                    "reference_dataset_id": DATASET_ID,
                }
            )
        return self._send({})

    def do_PATCH(self):
        self._body()
        CALLS.append(("PATCH", self.path))
        if self.path.startswith("/sessions/"):
            return self._send(
                {
                    "id": self.path.split("/")[2].split("?")[0],
                    "name": "x",
                    "start_time": "2026-11-29T00:00:00Z",
                    "tenant_id": str(uuid.uuid4()),
                    "reference_dataset_id": DATASET_ID,
                }
            )
        return self._send({})

    def log_message(self, *a):
        pass


def main() -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    os.environ.update(
        LANGSMITH_ENDPOINT=url,
        LANGSMITH_API_KEY="k",
        LANGSMITH_TRACING="true",
        LANGSMITH_TRACING_MODE="hybrid",
        LANGSMITH_PROJECT="spike-eval",
        PYDANTIC_AI_NO_BANNER="1",
    )
    for k in ("LANGSMITH_AGENT_ID", "LANGSMITH_AGENT_ENVIRONMENT"):
        os.environ.pop(k, None)

    spec = importlib.util.spec_from_file_location("ci_agent", sys.argv[1])
    agent = importlib.util.module_from_spec(spec)
    sys.modules["ci_agent"] = agent
    spec.loader.exec_module(agent)

    from langsmith import Client, get_current_run_tree
    from langsmith.evaluation import aevaluate
    from langsmith.integrations.otel import configure
    from langsmith.schemas import Example
    from opentelemetry import trace
    from pydantic_ai import Agent
    from pydantic_ai.messages import (
        ModelResponse,
        ToolCallPart,
        ToolReturnPart,
    )
    from pydantic_ai.models.function import FunctionModel

    assert configure(), "configure() failed"
    Agent.instrument_all()  # once per process
    client = Client()
    print("client otel_exporter set:", client.otel_exporter is not None)

    roots = {}
    for case in ("a", "b"):
        d = Path(tempfile.mkdtemp(prefix=f"case-{case}-")).resolve()
        (d / "marker.txt").write_text(f"MARKER-{case.upper()}\n")
        roots[case] = d

    live = {"now": 0, "max": 0}
    seen: dict[str, dict] = {}

    def model_for(case):
        async def fn(messages, info):
            await asyncio.sleep(0.3)  # let the other case interleave
            returns = [
                p
                for m in messages
                for p in getattr(m, "parts", [])
                if isinstance(p, ToolReturnPart)
            ]
            if not returns:
                return ModelResponse(
                    parts=[ToolCallPart("read_file", {"path": "marker.txt"})]
                )
            seen[case]["tool_content"] = str(returns[-1].content)
            out = info.output_tools[0].name
            return ModelResponse(
                parts=[
                    ToolCallPart(
                        out, {"summary": case, "checked": [], "findings": []}
                    )
                ]
            )

        return FunctionModel(fn)

    async def target(inputs: dict) -> dict:
        case = inputs["case"]
        live["now"] += 1
        live["max"] = max(live["max"], live["now"])
        rt = get_current_run_tree()
        seen[case] = {"run_id": str(rt.id), "trace_id": str(rt.trace_id)}
        ws = agent.Workspace(repo=roots[case], roots=[roots[case]])
        result = await agent.run_agent(
            model_for(case), "instr", f"case {case}", ws, timeout=30, max_requests=5
        )
        seen[case]["read"] = [str(p) for p in ws.read]
        live["now"] -= 1
        return {"summary": result.output.summary}

    examples = [
        Example(
            id=uuid.uuid4(),
            dataset_id=DATASET_ID,
            inputs={"case": c},
            outputs={},
            created_at="2026-11-29T00:00:00Z",
        )
        for c in ("a", "b")
    ]

    rows = []

    async def go():
        res = await aevaluate(
            target,
            data=examples,
            evaluators=[],
            max_concurrency=2,
            client=client,
            experiment_prefix="spike",
            upload_results=True,
        )
        async for r in res:
            rows.append(r)

    asyncio.run(go())
    client.flush()
    provider = trace.get_tracer_provider()
    provider.force_flush()
    provider.shutdown()

    ok = True
    print("max concurrent targets:", live["max"])
    if live["max"] < 2:
        ok = False
        print("FAIL: targets did not overlap")
    print("rows:", [(r["run"].outputs, r["example"].inputs) for r in rows])
    for case, info in seen.items():
        print(case, json.dumps(info))
        if info.get("tool_content", "").find(f"MARKER-{case.upper()}") < 0:
            ok = False
            print(f"FAIL: case {case} tool read the wrong content")
        if not info["read"] or any(
            not Path(p).is_relative_to(roots[case]) for p in info["read"]
        ):
            ok = False
            print(f"FAIL: case {case} read outside its worktree")

    by_span = {s["span"]: s for s in SPANS}
    print("span names:", sorted({s["name"] for s in SPANS}))
    tools = [s for s in SPANS if s["name"].startswith("execute_tool read_file")]
    print("execute_tool read_file spans:", len(tools))
    if len(tools) != 2:
        ok = False
        print("FAIL: expected one read_file span per case")
    for case, info in seen.items():
        tid = uuid.UUID(info["trace_id"]).hex
        rid_span = uuid.UUID(info["run_id"]).bytes[:8].hex()
        mine = [t for t in tools if t["trace"] == tid]
        other = [s for s in SPANS if s["trace"] == tid and s["name"].startswith("execute_tool")]
        print(f"case {case}: trace {tid} run-span {rid_span} tool spans {len(mine)}")
        if len(mine) != 1:
            ok = False
            print(f"FAIL: case {case} has {len(mine)} read_file spans in its trace")
            continue
        t = mine[0]
        blob = json.dumps(t["attrs"])
        if f"MARKER-{case.upper()}" not in blob:
            ok = False
            print(f"FAIL: case {case} tool span lacks its own marker: {blob[:300]}")
        other_case = "B" if case == "a" else "A"
        if f"MARKER-{other_case}" in json.dumps([s["attrs"] for s in SPANS if s["trace"] == tid]):
            ok = False
            print(f"FAIL: case {case} trace holds the other case's marker")
        chain, cur = [t["name"]], t
        while cur["parent"] and cur["parent"] in by_span:
            cur = by_span[cur["parent"]]
            chain.append(cur["name"])
        print(f"case {case} chain:", " <- ".join(chain), "| top parent:", cur["parent"])
        if cur["span"] != rid_span and cur["parent"] != rid_span:
            ok = False
            print(f"FAIL: case {case} chain does not reach its target run")
    case_traces = {uuid.UUID(i["trace_id"]).hex for i in seen.values()}
    # AsyncTarget spans come from the hybrid client's own exporter, with fresh
    # trace ids (a placement question, risk 1); only the agent's spans count here.
    stray = [
        s["name"] for s in SPANS if s["name"] != "AsyncTarget" and s["trace"] not in case_traces
    ]
    print("agent spans outside both case traces:", stray)
    if stray:
        ok = False
        print("FAIL: agent spans outside the case traces")
    for s in SPANS:
        if s["name"] == "AsyncTarget":
            print("info: AsyncTarget span", s["trace"], s["span"], "parent", s["parent"] or "-")
    other_calls = sorted({f"{m} {p.split('?')[0]}" for m, p in CALLS})
    print("server calls:", other_calls)
    server.shutdown()
    print("RESULT:", "risk does not hold" if ok else "risk holds")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
