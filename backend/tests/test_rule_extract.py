"""rule 抽取与文本提取的最小测试。"""

from app.agent.rule_impl import extract_resume_fields
from app.services.text_extract import extract_text

SAMPLE = """个人简历
姓名: 陈宇    性别: 男    年龄: 29
电话: 13800001001    邮箱: chenyu.demo@test.com
学历: 硕士    专业: 计算机科学与技术
工作年限: 6年
技能: Python PyTorch 大模型 LangChain RAG SQL
个人优势: 5年NLP与大模型项目经验，主导过千万级参数微调。
"""


def test_rule_extract_fields():
    f = extract_resume_fields(SAMPLE)
    assert f.name == "陈宇"
    assert f.phone == "13800001001"
    assert f.email == "chenyu.demo@test.com"
    assert f.gender == "男"
    assert f.age == 29
    assert f.education == "硕士"
    assert f.major.startswith("计算机")
    assert f.years_experience == 6
    assert "Python" in f.skills and "LangChain" in f.skills
    assert "微调" in f.strengths


def test_rule_extract_missing_fields_not_block():
    f = extract_resume_fields("随便一段没有联系方式的文字")
    assert f.name == ""
    assert f.phone is None
    assert f.skills == []


def test_text_extract_txt(tmp_path):
    p = tmp_path / "a.txt"
    p.write_bytes(SAMPLE.encode("utf-8"))
    from app.config import settings
    from app.storage.service import storage
    rel = storage.save("a.txt", SAMPLE.encode("utf-8"))
    text = extract_text(rel)
    assert "陈宇" in text
