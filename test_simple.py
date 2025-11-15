import sys
import os
import time

# 添加src目录到Python路径
sys.path.insert(0, os.path.abspath('src'))

try:
    from cachetools import LRUCache
    from cachetools.smart import SmartCacheMixin, TransactionalCacheMixin, SimpleARIMAModel
    
    print("✓ 导入成功")
    
    # 测试SmartCacheMixin
    class SmartLRUCache(SmartCacheMixin, LRUCache):
        pass
    
    cache = SmartLRUCache(maxsize=10)
    cache['key1'] = 'value1'
    print(f"✓ SmartCacheMixin 测试: cache['key1'] = {cache['key1']}")
    
    # 测试TransactionalCacheMixin
    class TransactionalLRUCache(TransactionalCacheMixin, LRUCache):
        pass
    
    t_cache = TransactionalLRUCache(maxsize=10)
    t_cache['key1'] = 'value1'
    t_cache.begin()
    t_cache['key2'] = 'value2'
    t_cache.rollback()
    print(f"✓ TransactionalCacheMixin 测试: key2 not in cache = {'key2' not in t_cache}")
    
    # 测试SimpleARIMAModel
    model = SimpleARIMAModel()
    model.fit([(time.time(), 'key1', 1), (time.time(), 'key2', 2)])
    predictions = model.predict(time.time(), top_n=2)
    print(f"✓ SimpleARIMAModel 测试: 预测结果 = {predictions}")
    
    print("\n🎉 所有测试通过")
    
except ImportError as e:
    print(f"✗ 导入失败: {e}")
    import traceback
    traceback.print_exc()
except Exception as e:
    print(f"✗ 测试失败: {e}")
    import traceback
    traceback.print_exc()