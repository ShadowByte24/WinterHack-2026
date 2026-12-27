from pathlib import Path

from sqlalchemy.exc import IntegrityError

from CTFd.cache import clear_pages
from CTFd.models import Pages, db

PAGES = {"rules": "Rules", "prizes": "Prizes"}


def load(app):
    """
    Put the Rules and Prizes pages in Admin > Pages, where they can be edited.

    The files in pages/ are only the first version. A page that already exists is
    never changed. To get the first version back, delete the page and restart CTFd.
    """
    if app.config["TESTING"]:
        return

    for route, title in PAGES.items():
        if Pages.query.filter_by(route=route).first():
            continue
        content = (Path(__file__).parent / "pages" / f"{route}.html").read_text("utf-8")
        db.session.add(Pages(title=title, route=route, content=content, format="html"))
        try:
            db.session.commit()
        except IntegrityError:
            # Another worker was faster
            db.session.rollback()
    clear_pages()
