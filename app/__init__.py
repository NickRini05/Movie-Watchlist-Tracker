# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""

# Import Flask
from flask import Flask

app = Flask(__name__)
app.config.from_object("app.config.Config")


# Import routing to render the pages
from app import views
