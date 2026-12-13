# kivy-web-demo

A [Kivy](https://kivy.org) app running in the browser, a kitchen sink:
a Box2D tumbler ([pyb2d3](https://github.com/DerThorsten/pyb2d3)) full of Kivy
logo balls, widgets, text input, a filtered list of 10000 rows, painting, bouncing balls, a GLSL shader, drum pads (sound) and stickers
to drag around.

**Live demo: https://derthorsten.github.io/kivy-web-demo/**

The app in `app/` is ordinary Kivy code (for Kivy 3.0), nothing in it is
specific to the browser. Try it locally: `pixi run serve`, then open
http://localhost:8000.

## Deploy your own app

1. Put your app in a directory `app/` with a `main.py` (plus kv files,
   images, sounds, ...).
2. Say what the page needs in a `pyproject.toml` (see the one here):

   ```toml
   [tool.pyjs-pack]
   appdir = "app"
   outdir = "site"
   dependencies = ["kivy"]
   pre-main = "kivy"
   ```

3. Build the page with [pyjs-pack](https://github.com/DerThorsten/pyjs-pack)
   and look at it:

       pip install pyjs-pack
       pyjs-pack build
       pyjs-pack serve

4. For GitHub Pages: copy `.github/workflows/pages.yml` into your repository
   and set *Settings → Pages → Source* to *GitHub Actions*. Every push to
   `main` then publishes the page.

### More packages

Packages your app imports come from
[emscripten-forge](https://emscripten-forge.org), built for the browser. Add
them to `dependencies`. This demo uses [pyb2d3](https://github.com/DerThorsten/pyb2d3)
for the tumbler:

    dependencies = ["kivy", "pyb2d3"]

Versions are optional (`"numpy >=2"`); their own dependencies come along.
Pure-Python packages that are not on emscripten-forge can go into `app/` as
plain source files, or into the page with `[[tool.pyjs-pack.python-packages]]`.

`site/` is static files, so any other static hosting works too. More options
and what is different in the browser: see the README of pyjs-pack.
