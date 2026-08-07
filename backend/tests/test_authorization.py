"""Unit tests for authorization confirmation (FR-002)."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from app.models import Project, Target, User, UserRole
from app.services.authorization import (
    AuthorizationRequiredError,
    confirm_authorization,
    require_authorization,
)


async def _make_target(db_session) -> Target:
    user = User(email="a@b.c", password_hash="x", role=UserRole.USER)
    db_session.add(user)
    await db_session.flush()
    project = Project(user_id=user.id, name="p")
    db_session.add(project)
    await db_session.flush()
    target = Target(
        project_id=project.id,
        url="https://example.com/",
        hostname="example.com",
        authorization_confirmed=False,
    )
    db_session.add(target)
    await db_session.flush()
    return target


class TestConfirmAuthorization:
    async def test_sets_authorization_confirmed_flag(self, db_session):
        target = await _make_target(db_session)
        assert target.authorization_confirmed is False

        await confirm_authorization(
            db_session, target_id=target.id, user_id=1, anonymous_session_id=None
        )

        reloaded = (
            await db_session.execute(select(Target).where(Target.id == target.id))
        ).scalar_one()
        assert reloaded.authorization_confirmed is True

    async def test_unknown_target_raises(self, db_session):
        with pytest.raises(ValueError):
            await confirm_authorization(db_session, target_id=9999, user_id=None, anonymous_session_id=None)


class TestRequireAuthorization:
    async def test_unconfirmed_target_raises(self, db_session):
        target = await _make_target(db_session)
        with pytest.raises(AuthorizationRequiredError):
            await require_authorization(target)

    async def test_confirmed_target_passes(self, db_session):
        target = await _make_target(db_session)
        target.authorization_confirmed = True
        await require_authorization(target)  # no exception
