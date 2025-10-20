import math

def simulate_climb_and_battery():
    print("📌 模擬 1 秒爬升距離 & 預估電池消耗時間（含 G 力計算）")

    # 使用者輸入
    try:
        mass_grams = float(input("請輸入物體重量（克）："))
        side_cm = float(input("請輸入正方形邊長（公分）："))
        thrust_grams = float(input("請輸入推力（克）："))

        voltage = float(input("請輸入電池電壓（伏特，例如 11.1）："))
        capacity_mAh = float(input("請輸入電池容量（mAh，例如 1500）："))
        efficiency = float(input("請輸入馬達效率（%）（建議 70~90）："))
    except ValueError:
        print("❌ 請輸入有效數字！")
        return

    # 單位轉換
    mass = mass_grams / 1000  # kg
    side_m = side_cm / 100  # m
    thrust = thrust_grams / 1000 * 9.81  # N
    capacity_Ah = capacity_mAh / 1000  # Ah
    efficiency_ratio = efficiency / 100  # 百分比轉小數

    # 常數
    g = 9.81  # m/s^2
    rho = 1.225  # 空氣密度
    Cd = 1.1  # 正方形阻力係數
    A = side_m ** 2  # 面積

    # 初始值
    v = 0.0
    y = 0.0
    t = 0.0
    dt = 0.001  # 步進時間
    max_a = 0.0  # 👉 紀錄最大加速度

    # 模擬 1 秒飛行
    while t < 1.0:
        weight = mass * g
        drag = 0.5 * rho * Cd * A * v**2
        net_force = thrust - weight - drag
        a = net_force / mass

        # 👉 更新最大加速度
        if a > max_a:
            max_a = a

        v += a * dt
        y += v * dt
        t += dt

    # 計算 G 力
    g_force = max_a / g

    # 計算電池消耗時間
    avg_speed = v / 2  # 假設加速到 v，平均速度為 v/2
    power_mech = thrust * avg_speed  # 機械功率 W
    power_elec = power_mech / efficiency_ratio  # 考慮效率後電功率（瓦）

    battery_energy_Wh = voltage * capacity_Ah  # 總能量（瓦時）
    battery_energy_J = battery_energy_Wh * 3600  # 轉為焦耳（J）

    flight_time_sec = battery_energy_J / power_elec if power_elec > 0 else 0

    # 顯示結果
    print(f"\n✅ 1 秒內爬升距離：約 {y:.2f} 公尺")
    print(f"📈 最終速度：約 {v:.2f} 公尺/秒")
    print(f"🧭 最大加速度：約 {max_a:.2f} m/s²")
    print(f"🌀 最大 G 力：約 {g_force:.2f} G")
    print(f"\n🔋 預估全推力飛行時間：約 {flight_time_sec:.1f} 秒")
    print(f"⚡ 推力功率需求：約 {power_mech:.1f} W，實際耗電約 {power_elec:.1f} W")

# 執行程式
simulate_climb_and_battery()
