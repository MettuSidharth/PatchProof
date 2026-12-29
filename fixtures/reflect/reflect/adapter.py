def status():
    loader = getattr(__import__("importlib"), "import_module")
    return loader("reflect.settings").enabled()
