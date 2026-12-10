# 에이전트 판단대로 움직인다: 수정이면 고친 브랜치로 PR, 재실행이면 시험을 다시 돌리고, 사람 호출이면 이슈를 연다
import json, os, pathlib, subprocess, sys

o = json.loads(pathlib.Path("medic_out.json").read_text())
rep, sub = o["report"], o["submitted"]
run_url = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
base, sha = os.environ["GITHUB_REF_NAME"], os.environ["GITHUB_SHA"][:7]


def sh(*cmd, inp=None):
    print("$", " ".join(cmd))
    return subprocess.run(cmd, input=inp, text=True, check=True, capture_output=True).stdout


meta = (f"\n\n---\n실패한 실행: {run_url}\n원인 커밋: {rep.get('culprit_commit') or sub.get('culprit_commit', '?')}, "
        f"원인 위치: {rep.get('root_cause_file', '?')} {rep.get('root_cause_function', '')}\n"
        f"전체 시험(검증 담당이 직접 실행): {o['summary']}, 제출 {o['attempts']}회, {o['seconds']}초, ${o['cost']}")
summary = [f"## 장애 대응 에이전트: {o['action']}", "", rep.get("summary") or sub.get("explanation", ""), ""]
code = 1
if o["action"] == "수정" and o["pass"] and o["diff"].strip():
    br = f"medic/fix-{sha}"
    sh("git", "switch", "-c", br)
    sh("git", "apply", "-", inp=o["diff"])
    sh("git", "commit", "-qam", rep.get("pr_title") or f"CI 실패 수정 ({sha})")
    sh("git", "push", "-q", "origin", br)
    url = sh("gh", "pr", "create", "--base", base, "--head", br, "--title", rep.get("pr_title") or f"CI 실패 수정 ({sha})",
             "--body", (rep.get("pr_body") or sub.get("explanation", "")) + meta).strip()
    summary.append(f"수정 PR: {url}")
elif o["action"] == "재실행":
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short"], text=True, capture_output=True)
    last = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ""
    summary.append(f"다시 돌린 결과: {last}")
    code = p.returncode
else:
    title = f"CI 실패, 사람 확인 필요 ({sha})"
    url = sh("gh", "issue", "create", "--title", title, "--body", (rep.get("summary") or sub.get("explanation", "")) + meta).strip()
    summary.append(f"이슈: {url}")
with open(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null"), "a") as f:
    f.write("\n".join(summary) + "\n")
print("\n".join(summary))
sys.exit(code)
