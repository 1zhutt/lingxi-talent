"""Day2 E2E 冒烟：登录 → 上传全部样例 → 队列 → 画像 → 语义检索 → 岗位匹配 → 可解释名单。

用法（服务已启动）：cd backend && .\\venv\\Scripts\\python.exe scripts/smoke_day2.py
"""

import sys
import time
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"
FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "resumes"


def main() -> None:
    print("health:", httpx.get(f"{BASE}/api/health", timeout=10).json()["data"])

    r = httpx.post(f"{BASE}/api/auth/login",
                   json={"username": "hr", "password": "hr123456"}, timeout=10).json()
    assert r["code"] == 0, r
    H = {"Authorization": f"Bearer {r['data']['token']}"}
    print("login: ok")

    all_files = sorted(FIXTURES.iterdir())
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(all_files)
    files = [("files", (p.name, p.read_bytes(), "application/octet-stream"))
             for p in all_files[:limit]]
    r = httpx.post(f"{BASE}/api/resumes/batch", files=files, headers=H, timeout=60).json()
    print("upload:", r["data"])

    for _ in range(450):  # ollama 模式较慢，最多等 15 分钟
        q = httpx.get(f"{BASE}/api/resumes/queue", headers=H, timeout=10).json()["data"]
        if q["waiting"] == 0 and q["running"] == 0:
            break
        time.sleep(2)
    print(f"queue done: completed={q['completed']} failed={q['failed']}")

    ps = httpx.get(f"{BASE}/api/profiles", headers=H, timeout=10).json()["data"]
    print(f"profiles: {ps['total']}")
    for it in ps["items"][:5]:
        print("  ", it["candidate_name"], "|", it["profile_title"], "| tags:", it["tag_ids"])

    pid = ps["items"][0]["id"]
    d = httpx.get(f"{BASE}/api/profiles/{pid}", headers=H, timeout=10).json()["data"]
    print("  radar:", d["abilities"])

    s = httpx.post(f"{BASE}/api/profiles/search", headers=H, timeout=180,
                   json={"query": "懂大模型微调、有金融背景的候选人", "top_k": 3}).json()
    print("search:", [(x["candidate_name"], x["similarity"]) for x in s["data"]])

    jobs = httpx.get(f"{BASE}/api/job-profiles", headers=H, timeout=10).json()["data"]["items"]
    job_id = jobs[0]["id"]
    print("use job:", jobs[0]["name"], f"(id={job_id})")

    t = httpx.post(f"{BASE}/api/job-profiles/{job_id}/match", headers=H, timeout=30,
                   json={}).json()
    task_id = t["data"]["task_id"]
    for _ in range(300):
        st = httpx.get(f"{BASE}/api/job-profiles/{job_id}/match-status",
                       headers=H, timeout=10).json()["data"]
        if st["status"] in ("completed", "failed"):
            break
        time.sleep(2)
    print("match:", st)

    sm = httpx.get(f"{BASE}/api/match-results/summary", headers=H, timeout=10,
                   params={"job_profile_id": job_id}).json()["data"]
    print("summary:", sm)

    lst = httpx.get(f"{BASE}/api/match-results", headers=H, timeout=10,
                    params={"job_profile_id": job_id, "page_size": 5}).json()["data"]
    print("top list:")
    for it in lst["items"]:
        print(f"  {it['total_score']}分 {'✓' if it['passed'] else '✗'} {it['candidate_name']} | {it['reason'][:60]}")

    detail = httpx.get(f"{BASE}/api/match-results/{lst['items'][0]['id']}",
                       headers=H, timeout=10).json()["data"]
    print("explain (逐条明细):")
    for c in detail["condition_detail"]:
        print("  ", c)

    logs = httpx.get(f"{BASE}/api/llm-logs", headers=H, timeout=10).json()["data"]
    print(f"llm_call_logs: {logs['total']} 条")
    print("\nDAY2 E2E OK ✅")


if __name__ == "__main__":
    main()
