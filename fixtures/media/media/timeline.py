from .timecode import frames

def duration(start,end,fps):
    return frames(end-start,fps)
