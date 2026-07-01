from flask import Blueprint

# Blueprint for version one of the API / views
version_one = Blueprint("api_v1", __name__)

# Import routes so they are registered with the blueprint
from . import routes  # noqa: E402,F401

