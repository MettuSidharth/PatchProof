from .units import celsius_to_fahrenheit
from .threshold import too_hot

def summary(celsius):
    return {"fahrenheit": celsius_to_fahrenheit(celsius), "warning": too_hot(celsius)}
