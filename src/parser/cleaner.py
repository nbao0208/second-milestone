import os

def contains_main_tex(path):
    """Search recursively for main.tex in directory and subdirectories."""
    for root, _, files in os.walk(path):
        if "main.tex" in files:
            return True
    return False