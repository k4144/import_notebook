import importlib.abc
import importlib.util
import json
import os
import sys

try:
    from IPython.core.interactiveshell import InteractiveShell
    _shell = InteractiveShell.instance()
except ImportError:
    _shell = None


class NotebookLoader(importlib.abc.Loader):
    def __init__(self, path):
        self.path = path

    def create_module(self, spec):
        return None  # use default module creation

    def exec_module(self, module):
        module.__file__ = self.path
        with open(self.path, "r", encoding="utf-8") as f:
            nb = json.load(f)

        for cell in nb.get("cells", []):
            if cell.get("cell_type") != "code":
                continue
            source = "".join(cell.get("source", []))
            if not source.strip():
                continue
            if _shell is not None:
                source = _shell.input_transformer_manager.transform_cell(source)
            exec(compile(source, self.path, "exec"), module.__dict__)


class NotebookFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        name = fullname.rsplit(".", 1)[-1]
        search_paths = path if path is not None else sys.path

        for base in search_paths:
            if not isinstance(base, str):
                continue
            # Let PathFinder handle regular packages and .py modules first
            if os.path.isfile(os.path.join(base, name, "__init__.py")):
                return None
            if os.path.isfile(os.path.join(base, f"{name}.py")):
                return None

            nb_path = os.path.join(base, f"{name}.ipynb")
            if os.path.isfile(nb_path):
                return importlib.util.spec_from_loader(
                    fullname, NotebookLoader(nb_path), origin=nb_path
                )
        return None


def install():
    if any(isinstance(f, NotebookFinder) for f in sys.meta_path):
        return
    # Insert right before PathFinder so .ipynb beats namespace folders
    for i, finder in enumerate(sys.meta_path):
        if getattr(finder, "__name__", None) == "PathFinder":
            sys.meta_path.insert(i, NotebookFinder())
            return
    sys.meta_path.append(NotebookFinder())



install()
