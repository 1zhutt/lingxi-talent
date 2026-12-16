"""生成样例简历：8 txt（中文）+ 1 docx（中文）+ 1 pdf（英文），全部虚构脱敏。

用法：cd backend && .\\venv\\Scripts\\python.exe scripts/gen_samples.py
"""

from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "resumes"
OUT.mkdir(parents=True, exist_ok=True)

SAMPLES = [
    dict(name="陈宇", phone="13800001001", email="chenyu.demo@test.com", gender="男", age=29,
         edu="硕士", major="计算机科学与技术", years=6,
         skills="Python PyTorch 大模型 LangChain RAG SQL",
         strengths="5年NLP与大模型项目经验，主导过千万级参数微调，有两篇顶会论文。",
         extra="工作经历：某AI公司 算法工程师 2020-2026，负责搜索推荐与LLM应用。"),
    dict(name="王峰", phone="13800001002", email="wangfeng.demo@test.com", gender="男", age=35,
         edu="本科", major="软件工程", years=10,
         skills="Java Spring 微服务 MySQL Redis Kubernetes Docker",
         strengths="10年后端架构经验，带领15人团队完成核心系统微服务化改造。",
         extra="工作经历：某银行科技部 架构师 2016-2026。"),
    dict(name="李梦琪", phone="13800001003", email="limq.demo@test.com", gender="女", age=24,
         edu="本科", major="统计学", years=2,
         skills="Python SQL Excel 数据分析 Pandas Tableau",
         strengths="两年电商数据分析经验，擅长用户行为分析与报表体系搭建。",
         extra="工作经历：某电商平台 数据分析师 2024-2026。"),
    dict(name="赵天宇", phone="13800001004", email="zhaoty.demo@test.com", gender="男", age=31,
         edu="博士", major="人工智能", years=4,
         skills="深度学习 计算机视觉 PyTorch C++ Python",
         strengths="博士毕业4年，人脸与检测方向，论文8篇，专利3项。",
         extra="工作经历：某研究院 副研究员 2022-2026。"),
    dict(name="孙晓雯", phone="13800001005", email="sunxw.demo@test.com", gender="女", age=27,
         edu="硕士", major="金融学", years=3,
         skills="Python SQL 数据分析 Excel 风控建模",
         strengths="金融+数据复合背景，风控评分卡与反欺诈模型经验，熟悉大模型微调应用。",
         extra="工作经历：某消费金融公司 风控建模 2023-2026。"),
    dict(name="周建国", phone="13800001006", email="zhoujg.demo@test.com", gender="男", age=42,
         edu="大专", major="机电一体化", years=18,
         skills="PLC 自动化 设备管理 生产管理",
         strengths="制造业18年，从技术员到设备主管，主持产线自动化改造。",
         extra="工作经历：某汽车零部件厂 设备主管 2008-2026。"),
    dict(name="吴思远", phone="13800001007", email="wusy.demo@test.com", gender="男", age=26,
         edu="本科", major="计算机科学", years=3,
         skills="JavaScript React Vue Node.js TypeScript Git",
         strengths="3年前端经验，主导两个从0到1的中后台系统，关注性能与体验。",
         extra="工作经历：某SaaS公司 前端工程师 2023-2026。"),
    dict(name="郑雅文", phone="13800001008", email="zhengyw.demo@test.com", gender="女", age=30,
         edu="硕士", major="工商管理", years=7,
         skills="项目管理 数据分析 SQL Excel 沟通协调",
         strengths="7年PMO经验，PMP认证，管理过3个千万级项目群。",
         extra="工作经历：某咨询公司 项目经理 2019-2026。"),
]


def resume_text(s: dict) -> str:
    return f"""个人简历
姓名: {s['name']}    性别: {s['gender']}    年龄: {s['age']}
电话: {s['phone']}    邮箱: {s['email']}
学历: {s['edu']}    专业: {s['major']}
工作年限: {s['years']}年
技能: {s['skills']}
个人优势: {s['strengths']}
{s['extra']}
期望城市: 杭州
"""


def main() -> None:
    # 8 份 txt
    for i, s in enumerate(SAMPLES, 1):
        (OUT / f"sample_{i:02d}_{s['name']}.txt").write_text(resume_text(s), encoding="utf-8")

    # 1 份 docx
    import docx
    d = docx.Document()
    s = SAMPLES[0]
    d.add_heading("个人简历", 0)
    d.add_paragraph(f"姓名: {s['name']}    性别: {s['gender']}    年龄: {s['age']}")
    d.add_paragraph(f"电话: {s['phone']}    邮箱: {s['email']}")
    d.add_paragraph(f"学历: {s['edu']}    专业: {s['major']}")
    d.add_paragraph(f"工作年限: {s['years']}年")
    d.add_paragraph(f"技能: {s['skills']}")
    d.add_paragraph(f"个人优势: {s['strengths']}")
    d.add_paragraph(s["extra"])
    d.save(OUT / "sample_09_docx_陈宇.docx")

    # 1 份极简 PDF（英文，Helvetica 内建字体）
    lines = [
        "RESUME",
        "Name: David Lin    Gender: Male    Age: 33",
        "Phone: 13900002001    Email: davidlin.demo@test.com",
        "Education: Bachelor  Major: Computer Science",
        "Years of experience: 8",
        "Skills: Python Go Docker Kubernetes Redis distributed systems",
        "Strengths: 8 years backend and infrastructure, led a 10-person",
        "platform team, rich experience in high-concurrency systems.",
    ]
    content = "BT /F1 11 Tf 50 750 Td 15 TL\n" + "\n".join(
        f"({l.replace('(', '[').replace(')', '[')}) Tj T*" for l in lines) + "\nET"
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content.encode() + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    buf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(buf))
        buf += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(buf)
    buf += f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        buf += f"{off:010d} 00000 n \n".encode()
    buf += (f"trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF").encode()
    (OUT / "sample_10_pdf_David.docx.pdf").write_bytes(bytes(buf))

    print(f"generated {len(list(OUT.iterdir()))} samples -> {OUT}")


if __name__ == "__main__":
    main()
