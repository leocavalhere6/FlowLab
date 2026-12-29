"""The demo guest is seeded with stable, fictional, workspace-scoped resources."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.channels.models import Channel
from app.contacts.models import ConsentEvent, Contact
from app.demo_seed import seed_guest_workspace
from app.models.user import User
from app.shared.enums import Role
from app.templates.models import Template
from app.workspaces.models import Workspace, WorkspaceMember


def test_demo_guest_seed_is_idempotent(db_session: Session) -> None:
    user = seed_guest_workspace(
        db_session,
        email="guest@example.test",
        password="fictitious-demo-password",
    )
    workspace = db_session.execute(select(Workspace)).scalar_one()
    member = db_session.execute(select(WorkspaceMember)).scalar_one()
    assert member.user_id == user.id
    assert member.workspace_id == workspace.id
    assert member.role == Role.GUEST
    assert db_session.execute(select(Channel)).scalar_one().status == "CONNECTED"
    assert db_session.execute(select(Contact)).scalar_one().contact_reference == "demo-contact-001"
    assert db_session.execute(select(Template)).scalar_one().status == "ACTIVE"
    assert db_session.execute(select(ConsentEvent)).scalar_one().action == "GRANTED"

    second_user = seed_guest_workspace(
        db_session,
        email="guest@example.test",
        password="ignored-on-existing-account",
    )
    assert second_user.id == user.id
    assert db_session.scalar(select(func.count(User.id))) == 1
