from flask import Blueprint, render_template

blueprint = Blueprint("winterhack", __name__)


@blueprint.route("/rules")
def rules():
    """Public, no login needed. The text is in the theme: templates/rules.html"""
    return render_template("rules.html", title="Rules")


@blueprint.route("/prizes")
def prizes():
    """Public, no login needed. The text is in the theme: templates/prizes.html"""
    return render_template("prizes.html", title="Prizes")


def load(app):
    app.register_blueprint(blueprint)
