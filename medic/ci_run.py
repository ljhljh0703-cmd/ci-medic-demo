# CI가 실패하면 깃허브 Actions 안에서 돈다: 격리 사본에서 원인을 찾고 조치(수정, 재실행, 사람 호출)를 정해 medic_out.json 에 남긴다
import json, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from workspace import RepoWorkspace
import agent

log = pathlib.Path("ci_log.txt").read_text()[-6000:]
ws = RepoWorkspace(".", ci_log="CI 실패 (명령 pytest -q --tb=short -x)\n" + log)
try:
    r = agent.run_multi(ws, os.environ.get("MEDIC_FIXER", "claude-sonnet-5-5"))
    diff = ws.diff()
finally:
    ws.close()
rep = r.get("report") or {}
sub = r.get("submitted") or {}
out = {"action": rep.get("action") or sub.get("action") or "수정", "pass": r["verify"]["pass"], "summary": r["verify"]["summary"],
       "diff": diff, "report": rep, "submitted": sub, "plan": r.get("plan"), "gate": r.get("gate"),
       "cost": r["cost"], "seconds": r["seconds"], "attempts": r["attempts"], "tools": [x["tool"] for x in r["log"]]}
pathlib.Path("medic_out.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({k: out[k] for k in ("action", "pass", "summary", "cost", "seconds", "attempts")}, ensure_ascii=False))
