"""The pytest pythonpath resolves bare module names the way the scripts do.

`rag` is both a directory and rag/rag.py. The module wins only while rag/ has no
__init__.py; adding one would silently turn every `import rag` into the package.
"""


def test_rag_resolves_to_module_not_directory():
    import rag

    assert rag.__file__ is not None and rag.__file__.endswith("rag/rag.py")
