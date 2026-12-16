"""Day1 冒烟：健康检查 → 上传 3 份样例（txt/docx/pdf）→ 轮询队列 → 查看解析结果。

用法（服务已启动）：cd backend && .\\venv\\Scripts\\python.exe scripts/smoke_day1.py
"""

import time
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"
FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "resumes"


def main() -> None:
    r = httpx.get(f"{BASE}/api/health", timeout=10).json()
    print("health:", r)

    files = []
    for name in ("sample_01_陈宇.txt", "sample_09_docx_陈宇.docx", "sample_10_pdf_David.docx.pdf"):
        p = FIXTURES / name
        files.append(("files", (name, p.read_bytes(),
                                "application/octet-stream")))
    r = httpx.post(f"{BASE}/api/resumes/batch", files=files, timeout=30).json()
    print("upload:", r)

    for _ in range(30):
        q = httpx.get(f"{BASE}/api/resumes/queue", timeout=10).json()["data"]
        print(f"queue: waiting={q['waiting']} running={q['running']} "
              f"completed={q['completed']} failed={q['failed']}")
        if q["waiting"] == 0 and q["running"] == 0:
            break
        time.sleep(2)

    for it in q["items"]:
        print(" task:", it["filename"], it["status"], it.get("error_message") or "")

    lst = httpx.get(f"{BASE}/api/resumes", params={"status": "completed"}, timeout=10).json()
    print("completed resumes:", lst["data"]["total"])
    for item in lst["data"]["items"]:
        d = httpx.get(f"{BASE}/api/resumes/{item['id']}", timeout=10).json()["data"]
        p = d["parsed"]
        if p:
            print(f"  {p['name']} | {p['phone']} | {p['education']} | "
                  f"{p['years_experience']}年 | skills={p['skills'][:5]}")


if __name__ == "__main__":
    main()
