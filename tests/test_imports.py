"""The pytest pythonpath resolves bare module names the way the scripts do.

`rag` is both a directory and rag/rag.py. The module wins only while rag/ has no
__init__.py; adding one would silently turn every `import rag` into the package.
Resolved with find_spec rather than imported: rag.py builds an OpenAI client at
import time, and tests must run without OPENAI_API_KEY.
"""
import importlib.util


def test_rag_resolves_to_module_not_directory():
    spec = importlib.util.find_spec("rag")

    assert spec is not None and spec.origin is not None
    assert spec.origin.endswith("rag/rag.py")
