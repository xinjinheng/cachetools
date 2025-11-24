#!/usr/bin/env python3
"""Script to trace the import process and identify errors."""

import sys
import trace

# Add src directory to Python path
sys.path.insert(0, 'src')

# Create a tracer
tracer = trace.Trace(count=False, trace=True)

# Run the import in the tracer
result = tracer.run("import cachetools")

# Print any exceptions
if result.failed:
    print(f"Exception occurred: {result.exc_type} {result.exc_value}")
    traceback.print_tb(result.exc_traceback)
