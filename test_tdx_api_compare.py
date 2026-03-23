#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试pytdx不同API获取600468"""

import sys
sys.path.insert(0, '.')

from pytdx.hq import TdxHq_API

api = TdxHq_API(auto_retry=True, raise_exception=False)
if api.connect('124.71.187.122', 7709):
    print("连接成功!")

    print("\n1. get_market_snapshot('600468.SH'):")
    try:
        result = api.get_market_snapshot('600468.SH')
        print(f"  结果: {result}")
    except Exception as e:
        print(f"  错误: {e}")

    print("\n2. get_security_quotes([(1, '600468')]):")
    try:
        result = api.get_security_quotes([(1, '600468')])
        print(f"  结果: {result}")
    except Exception as e:
        print(f"  错误: {e}")

    print("\n3. get_instrument_quote('600468.SH'):")
    try:
        result = api.get_instrument_quote('600468.SH')
        print(f"  结果: {result}")
    except Exception as e:
        print(f"  错误: {e}")

    api.disconnect()
else:
    print("连接失败!")