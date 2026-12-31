"""Parse the bundle with okf's MCP server code and show what it sees of 0082."""
import importlib.util, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("okf_mcp", "/home/vscode/workspace/apm_modules/scaccogatto/okf-skills/servers/okf_mcp.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for cid, _path, meta, _body in m.concepts(Path(".okf")):
    if cid.startswith("decisions/0082"):
        print("okf_mcp parsed", cid, "related =", meta.get("related"))
        print("card:", m.card(cid, meta))
        print("sources edges:", m.source_resources(meta))
        sys.exit(0)
sys.exit("okf_mcp did not list 0082")
