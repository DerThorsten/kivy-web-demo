# kivy-web-demo

A [Kivy](https://kivy.org) app running in the browser, a kitchen sink:
widgets, text input, a filtered list of 10000 rows, painting, bouncing balls,
a GLSL shader, drum pads (sound) and stickers to drag around.

The app in `app/` is ordinary Kivy code, nothing in it is specific to the
browser. It is written for Kivy 3.0 (the version built for the browser), so
running it on the desktop (`python app/main.py`) needs Kivy 3.0 there too.

## Try it

    pixi run serve      # builds site/ and serves it on http://localhost:8000

## How it works

- Python in the browser is [pyjs](https://github.com/emscripten-forge/pyjs)
  (CPython compiled to WebAssembly). Its runtime contains SDL3 and WebGL2.
- Kivy and its dependencies are conda packages of
  [emscripten-forge](https://emscripten-forge.org), built for WebAssembly.
- Kivy's deploy tool (`kivy/tools/web/deploy.py`) writes a static page: the
  pyjs runtime, the packages and your app directory as an archive. The
  packages are solved at build time like any conda environment (with
  [py-rattler](https://github.com/conda/rattler)) and pinned in the page: no
  solver in the browser. The tool needs py-rattler, not Kivy.

The result (`site/`) is static files: any web server or static hosting works.

## Deploy your own app

1. Put your app in a directory with a `main.py` (plus kv files, images, ...).
   The whole directory is shipped and is the working directory in the browser.
2. Build the page:

       pip install py-rattler
       git clone --depth 1 --branch web https://github.com/DerThorsten/kivy .kivy
       python .kivy/kivy/tools/web/deploy.py app --out site

   (Once the tool is in a Kivy release: `python -m kivy.tools.web.deploy app --out site`.)
3. Look at it: `python -m http.server -d site 8000`.

Options are flags of the tool or keys of an `app/deploy.json`:

| key        | meaning                                                         |
|------------|-----------------------------------------------------------------|
| `title`    | the page title                                                  |
| `main`     | the file that is started (default `main.py`)                    |
| `packages` | more packages as conda specs, e.g. `["numpy", "scipy >=1.15"]`: from emscripten-forge, pure python ones also from conda-forge |

## GitHub Pages

`.github/workflows/pages.yml` builds the page on every push to `main` and
publishes it. Copy it into your repository and set
*Settings → Pages → Source* to *GitHub Actions*.

## What is different in the browser

- `App.run()` returns at once: the browser calls Kivy once per frame. Code
  after `run()` runs while the app is still open.
- No threads: `AsyncImage`, `UrlRequest` and `kivy.loader` do not work.
- No video and no camera.
- Files written at runtime live in memory and are gone after a reload.
