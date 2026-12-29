import importlib as il
def check(value):
    return il.import_module("garden.soil").dry(value)
