import sys
import os

# Add src to path
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, 'src')
sys.path.insert(0, src_dir)

print(f"Current directory: {current_dir}")
print(f"Source directory: {src_dir}")

# Try to import
print("Trying to import cachetools...")
try:
    import cachetools
    print(f"✓ cachetools imported successfully, version: {cachetools.__version__}")
except Exception as e:
    print(f"❌ Failed to import cachetools: {e}")
    import traceback
    traceback.print_exc()

print("Trying to import cachetools.smart...")
try:
    import cachetools.smart
    print("✓ cachetools.smart imported successfully")
except Exception as e:
    print(f"❌ Failed to import cachetools.smart: {e}")
    import traceback
    traceback.print_exc()
