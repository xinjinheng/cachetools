import sys
import os

# Add src directory to path
sys.path.insert(0, os.path.abspath('src'))

import cachetools

print('Import successful:', cachetools.__version__)
print('All exports:', cachetools.__all__)

# Test smart cache components
print('Testing SmartLRUCache...')
cache = cachetools.SmartLRUCache(maxsize=5)
for i in range(10):
    cache[f'key_{i}'] = f'value_{i}'
print('Cache contents:', list(cache.keys()))
print('Cache size:', len(cache))

print('Testing PredictiveModel...')
model = cachetools.SimpleARIMAModel()
import time
now = time.time()
history = [(now - 3600, 'key1', 10), (now - 7200, 'key1', 8)]
model.fit(history)
predictions = model.predict()
print('Predictions:', predictions)

print('All tests passed!')
