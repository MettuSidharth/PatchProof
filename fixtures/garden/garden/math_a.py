from . import math_b

def clamp(value):
    return max(0, value)

def adjusted(value):
    return math_b.scale(clamp(value))
