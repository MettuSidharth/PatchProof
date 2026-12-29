from . import math_a

def scale(value):
    return value * 2

def safe(value):
    return math_a.clamp(value)
