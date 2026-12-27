from pathlib import Path

from sqlalchemy.exc import IntegrityError

from CTFd.cache import clear_pages
from CTFd.models import Pages, db
from CTFd.utils import get_config, set_config

PAGES = {"rules": "Rules", "prizes": "Prizes"}


def first_version(route):
    return (Path(__file__).parent / "pages" / f"{route}.html").read_text("utf-8")


def add_pages():
    """A page that already exists is never changed."""
    for route, title in PAGES.items():
        if Pages.query.filter_by(route=route).first():
            continue
        page = Pages(
            title=title, route=route, content=first_version(route), format="html"
        )
        db.session.add(page)
        try:
            db.session.commit()
        except IntegrityError:
            # Another worker was faster
            db.session.rollback()


def fill_home_page():
    """Happens once. The text that was in the index page is kept as the draft index-old."""
    index = Pages.query.filter_by(route="index").first()
    if index is None or get_config("winterhack_home_page"):
        return
    old = Pages(
        title="Old home page",
        route="index-old",
        content=index.content,
        format=index.format,
        draft=True,
        hidden=True,
    )
    db.session.add(old)
    index.content = first_version("index")
    index.format = "html"
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return
    set_config("winterhack_home_page", True)


def load(app):
    """
    Put the home, Rules and Prizes pages in Admin > Pages, where they can be edited.

    The files in pages/ are only the first version. To get the first version of
    Rules or Prizes back, delete the page and restart CTFd.
    """
    if app.config["TESTING"]:
        return

    add_pages()
    fill_home_page()
    clear_pages()
