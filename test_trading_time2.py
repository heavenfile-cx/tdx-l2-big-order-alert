import datetime

def is_trading_time():
    now = datetime.datetime.now()
    weekday = now.weekday()
    time_str = now.strftime("%H%M%S")
    
    print(f"当前时间: {now}")
    print(f"星期: {weekday} (0=周一, 6=周日)")
    print(f"时间字符串: {time_str}")
    
    # A股交易时间
    if weekday < 5:
        if "093000" <= time_str <= "113000":
            print("✅ A股交易时间 (上午)")
            return True
        if "130000" <= time_str <= "150000":
            print("✅ A股交易时间 (下午)")
            return True
    
    # 美股交易时间（北京时间）
    if weekday < 5:
        month = now.month
        if 3 <= month <= 11:
            if time_str >= "213000" or time_str <= "040000":
                print("✅ 美股交易时间 (夏令时: 21:30-04:00)")
                return True
        else:
            if time_str >= "223000" or time_str <= "050000":
                print("✅ 美股交易时间 (冬令时: 22:30-05:00)")
                return True
    
    print("❌ 非交易时间")
    return False

is_trading_time()
