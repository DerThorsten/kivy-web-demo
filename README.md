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
2. Build the page with
   [kivy-webpacker](https://github.com/DerThorsten/kivy-webpacker) and look
   at it:

       pip install kivy-webpacker
       kivy-webpacker app --out site
       python -m http.server -d site 8000

3. For GitHub Pages: copy `.github/workflows/pages.yml` into your repository
   and set *Settings → Pages → Source* to *GitHub Actions*. Every push to
   `main` then publishes the page.

`site/` is static files, so any other static hosting works too. Options
(more packages, the page title, ...) and what is different in the browser:
see the README of kivy-webpacker.
