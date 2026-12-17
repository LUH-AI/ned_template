import automl_sphinx_theme
import datetime

__author__ = """LUHAI Robots"""
__version__ = """0.1.0"""
__copyright__ = f"Copyright {datetime.date.today().strftime('%Y')}, LUHAI Robots"


options = {
    "copyright": __copyright__,
    "author": __author__,
    "version": __version__,
    "name": "Ned",
    "html_theme_options": {
        "github_url": "https://github.com/LUH-AI/ned_template",
        "twitter_url": "https://twitter.com/automl_org?lang=de",
    }
}

automl_sphinx_theme.set_options(globals(), options)

# automl_sphinx_theme adds a broken templates path ("['...']/templates") that
# Sphinx >= 9 rejects; the theme's setup() already registers the correct one.
templates_path = [p for p in templates_path if not p.startswith("[")]  # noqa: F821

# The theme enables a sphinx-gallery for ../examples; our demos are plain scripts.
extensions = [e for e in extensions if e != "sphinx_gallery.gen_gallery"]  # noqa: F821
