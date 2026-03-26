import time

print(f"当前时间戳: {time.time()}")
print(f"预警时间戳 1774274075 = {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(1774274075))}")
print(f"快照时间戳 1774277850 = {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(1774277850))}")
