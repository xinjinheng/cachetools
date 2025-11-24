#!/usr/bin/env python3
"""Script to check for syntax errors in the cachetools module."""

import py_compile
import sys

# Compile the __init__.py file and capture any errors
try:
    py_compile.compile('src\cachetools\__init__.py', doraise=True)
    print("No syntax errors found in src\cachetools\__init__.py")
except py_compile.PyCompileError as e:
    print(f"Syntax error found in src\cachetools\__init__.py:")
    print(f"Line {e.lineno}: {e.msg}")
    print(f"Error text: {e.text.strip()}")
except Exception as e:
    print(f"Error compiling file: {e}")
