import sys
import os

# 直接将src目录添加到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

print("Testing cachetools.smart import...")

# 尝试导入smart模块
result = os.system(f"{sys.executable} -c 'import cachetools.smart; print("Import successful")'")

if result == 0:
    print("✓ Import successful")
else:
    print("❌ Import failed")
    print(f"Exit code: {result}")
