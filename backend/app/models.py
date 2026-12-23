from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint

from .database import Base


def utcnow():
    """统一使用无时区的 UTC 时间戳存库"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    nickname = Column(String(50), nullable=False, index=True)  # 允许重复，展示时以 @username 区分
    avatar_path = Column(String(255), nullable=True)
    joined_at = Column(DateTime, default=utcnow)
    birthday_month = Column(Integer, nullable=True)  # 生日月 1-12（全员可见，用于生日提醒）
    birthday_day = Column(Integer, nullable=True)  # 生日日 1-31


class Record(Base):
    __tablename__ = "records"
    id = Column(Integer, primary_key=True)
    author_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    content = Column(Text, nullable=False)
    points = Column(Integer, default=0, nullable=False)  # 发布者手动输入的本次糖度分值
    happened_at = Column(DateTime, index=True, nullable=True)  # 事件时间（本地时间）
    location_name = Column(String(255), nullable=True)
    tag = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    deleted_at = Column(DateTime, nullable=True)  # 回收站软删除标记


class RecordMember(Base):
    __tablename__ = "record_members"
    id = Column(Integer, primary_key=True)
    record_id = Column(Integer, ForeignKey("records.id"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)


class RecordScore(Base):
    """成员对记录的糖度打分：每人一条（可修改），记录最终糖度 = 所有打分均值"""
    __tablename__ = "record_scores"
    id = Column(Integer, primary_key=True)
    record_id = Column(Integer, ForeignKey("records.id"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    points = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=utcnow)
    __table_args__ = (UniqueConstraint("record_id", "user_id", name="uq_record_score_user"),)


class Photo(Base):
    __tablename__ = "photos"
    id = Column(Integer, primary_key=True)
    record_id = Column(Integer, ForeignKey("records.id"), index=True, nullable=True)
    file_path = Column(String(255), nullable=False)
    thumb_path = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=utcnow)
    uploader_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # 上传者（相册裸传显示用；发布流即记录作者）
    kept = Column(Boolean, default=False, nullable=False)  # 相册直传（不挂动态）标记：豁免孤儿清理


class PointsLog(Base):
    """加分流水：榜单、战报、撤销都靠它；record_id 为 NULL 表示人工修正"""
    __tablename__ = "points_log"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    record_id = Column(Integer, ForeignKey("records.id"), nullable=True)
    points = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=utcnow, index=True)


class ScoreFix(Base):
    """人工修正分数的留痕记录"""
    __tablename__ = "score_fixes"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)
    points = Column(Integer, nullable=False)
    reason = Column(String(255), nullable=True)
    operator_id = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=utcnow)


class Comment(Base):
    __tablename__ = "comments"
    id = Column(Integer, primary_key=True)
    record_id = Column(Integer, ForeignKey("records.id"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow)


class Reaction(Base):
    __tablename__ = "reactions"
    id = Column(Integer, primary_key=True)
    record_id = Column(Integer, ForeignKey("records.id"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    emoji = Column(String(16), nullable=False)
    created_at = Column(DateTime, default=utcnow)


class ReportSnapshot(Base):
    __tablename__ = "report_snapshots"
    id = Column(Integer, primary_key=True)
    week_start = Column(String(10), unique=True, index=True, nullable=False)  # 周一日期 YYYY-MM-DD
    data = Column(Text, nullable=False)  # JSON
    created_at = Column(DateTime, default=utcnow)


class Anniversary(Base):
    """纪念日：每年重复（月-日），可选起始年份用于展示「第 N 年」"""
    __tablename__ = "anniversaries"
    id = Column(Integer, primary_key=True)
    title = Column(String(100), nullable=False)
    month = Column(Integer, nullable=False)  # 1-12
    day = Column(Integer, nullable=False)  # 1-31
    year = Column(Integer, nullable=True)  # 起始年份（可选）
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow)


class SiteSetting(Base):
    """站点开关等运行时设置（键值对），如 registration_enabled"""
    __tablename__ = "site_settings"
    key = Column(String(50), primary_key=True)
    value = Column(String(255), nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
