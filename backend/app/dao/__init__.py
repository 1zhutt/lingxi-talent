from app.dao.repository import BaseRepository
from app.models.job import JobProfile
from app.models.match import MatchResult, MatchTask
from app.models.profile import TalentProfile, TalentTag
from app.models.resume import ParsedResume, ParseLog, ParseTask, ResumeFile
from app.models.system import LLMCallLog, User


class ResumeFileRepo(BaseRepository):
    model = ResumeFile


class ParseTaskRepo(BaseRepository):
    model = ParseTask


class ParseLogRepo(BaseRepository):
    model = ParseLog


class ParsedResumeRepo(BaseRepository):
    model = ParsedResume


class TalentTagRepo(BaseRepository):
    model = TalentTag


class TalentProfileRepo(BaseRepository):
    model = TalentProfile


class JobProfileRepo(BaseRepository):
    model = JobProfile


class MatchResultRepo(BaseRepository):
    model = MatchResult


class MatchTaskRepo(BaseRepository):
    model = MatchTask


class LLMCallLogRepo(BaseRepository):
    model = LLMCallLog


class UserRepo(BaseRepository):
    model = User
