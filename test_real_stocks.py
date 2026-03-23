import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")
from tdx_unified_server_with_consumer import TDXUnifiedServer, get_consumer_api
import time

server = TDXUnifiedServer()
print("监控股票列表:", server.monitor_stocks)

server.start()
time.sleep(1)

api = get_consumer_api()
quotes = api.get_batch_quotes(server.monitor_stocks)

print()
print("实际行情:")
for code, quote in quotes.items():
    if quote:
        print(f"{code} {quote.get('name', '')} 最新价:{quote.get('last_price', 0)}")

server.stop()