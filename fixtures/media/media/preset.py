from importlib import import_module as load

def apply(name,value):
    return load("media."+name).normalize(value)
