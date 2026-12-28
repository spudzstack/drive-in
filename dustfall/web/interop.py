"""Small helpers for calling JavaScript libraries from Python."""

from pyodide.ffi import create_proxy, to_js
from pyscript import document, window
from pyscript.js_modules import three


def js(**options):
    """A plain JavaScript object, for APIs that take an options argument."""
    return to_js(options, dict_converter=window.Object.fromEntries)


def on(target, event, handler, **options):
    target.addEventListener(event, create_proxy(handler), js(**options))


def element(element_id):
    return document.getElementById(element_id)


def mesh(geometry, material, position=(0, 0, 0), scale=(1, 1, 1), shadow=False):
    m = three.Mesh.new(geometry, material)
    m.position.set(*position)
    m.scale.set(*scale)
    m.castShadow = shadow
    return m
