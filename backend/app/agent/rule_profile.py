"""画像/评分的 rule 回落实现（启发式，与模型输出同构）。"""

from app.schemas.profile import RADAR_DIMENSIONS, ProfileData
from app.schemas.match import SoftScore

EDU_PCT = {"大专": 0.6, "本科": 0.8, "硕士": 0.9, "博士": 1.0}


def rule_profile(fields: dict, tag_names: list[str]) -> ProfileData:
    """基于结构化字段的启发式画像。"""
    skills = fields.get("skills") or []
    years = int(fields.get("years_experience") or 0)
    edu_pct = EDU_PCT.get(fields.get("education") or "", 0.5)

    tech = min(100, 30 + len(skills) * 8 + years * 3)
    practice = min(100, 20 + years * 8)
    biz = min(100, 30 + years * 5)
    learn = max(40, min(100, 100 - years * 3))
    comm = 60
    lead = min(100, 30 + years * 4)

    picked = [t for t in tag_names if any(t.lower() in (s or "").lower() or
              (s or "").lower() in t.lower() for s in skills)][:6]
    if years >= 8:
        picked.append("资深")
    if learn >= 80:
        picked.append("高潜")
    if lead < 50:
        picked.append("缺管理经验")

    strengths = [f"{skills[0]}等 {len(skills)} 项技能" ] if skills else []
    if years:
        strengths.append(f"{years} 年工作经验")
    if fields.get("strengths"):
        strengths.append(fields["strengths"][:100])

    weaknesses = []
    if lead < 50:
        weaknesses.append("管理经验待积累")
    if not skills:
        weaknesses.append("技能信息不足")

    return ProfileData(
        profile_title=f"{fields.get('education') or '学历未知'}·{years}年经验"
                      f"·{(skills[0] if skills else '综合型')}方向",
        summary=f"{fields.get('name') or '候选人'}，{fields.get('education') or '学历未明'}，"
                f"{years} 年经验，技能 {len(skills)} 项。" + (fields.get("strengths") or "")[:80],
        strengths=strengths[:5], weaknesses=weaknesses[:5] or ["暂无明显短板记录"],
        abilities=dict(zip(RADAR_DIMENSIONS, [tech, practice, comm, learn, biz, lead])),
        tag_names=sorted(set(picked))[:8] or ["待观察"],
        recommendation="建议结合面试进一步验证软性能力。",
    )


def rule_soft_score(job_extra: str, candidate_text: str) -> SoftScore:
    """关键词重合启发式：补充要求命中的词越多分越高。"""
    if not job_extra.strip():
        return SoftScore(score=60, reason="岗位无补充要求，取中性分")
    words = [w for w in job_extra.replace("，", " ").replace("、", " ").split() if len(w) >= 2]
    hit = [w for w in words if w in candidate_text]
    ratio = len(hit) / len(words) if words else 0
    score = int(40 + ratio * 60)
    reason = f"补充要求关键词命中 {len(hit)}/{len(words)}：{'、'.join(hit[:4])}" if hit \
        else "补充要求关键词未命中"
    return SoftScore(score=min(score, 95), reason=reason)
