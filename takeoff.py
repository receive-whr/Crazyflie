# -*- coding: utf-8 -*-
"""
Crazyflie 无人机起飞降落程序

功能：
    1. 连接无人机
    2. 解锁电机安全锁
    3. 起飞至指定高度
    4. 悬停一段时间
    5. 缓慢降落至地面
    6. 锁定电机

使用方法：
    python takeoff.py

硬件要求：
    - Crazyflie 2.x 无人机
    - Crazyradio PA USB 适配器
    - Flow Deck（用于稳定悬停）
"""

# 导入系统模块
import sys
import time

# 配置 libusb 后端（解决 Windows 下 pyusb 找不到驱动的问题）
try:
    import libusb_package
    import usb.backend.libusb1
    # 指定 libusb DLL 路径，让 pyusb 能找到正确的 USB 驱动
    usb.backend.libusb1.get_backend(find_library=lambda x: libusb_package.get_library_path())
except Exception:
    # 配置失败不影响程序运行，继续执行
    pass

# 导入 cflib 库（Crazyflie 官方 SDK）
import cflib.crtp                      # 初始化无线电驱动
from cflib.crazyflie import Crazyflie  # 无人机核心对象
from cflib.crazyflie.log import LogConfig       # 日志配置对象
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie  # 同步连接封装
from cflib.crazyflie.syncLogger import SyncLogger        # 同步日志读取

# =====================================================================
# 飞行参数配置（根据需要修改）
# =====================================================================
import math

URI = 'radio://0/80/2M/E7E7E7E7E7'  # 连接地址：radio://dongle号/频道/速率/地址
HEIGHT = 0.5                         # 起飞目标高度（单位：米）
HOVER = 3                            # 悬停时间（单位：秒）
LAND_TIME = 5                        # 降落时间（单位：秒），时间越长降落越慢
CIRCLE_RADIUS = 0.5                  # 圆半径（单位：米）
CIRCLE_POINTS = 12                   # 圆周上的点数（越多越圆）
CIRCLE_TIME = 6.0                    # 绕一圈的总时间（单位：秒）


# =====================================================================
# 辅助函数
# =====================================================================
def read_log(scf, var):
    """
    读取无人机日志变量
    
    参数：
        scf: SyncCrazyflie 对象（已连接的无人机）
        var: 日志变量名（如 'supervisor.info'）
    
    返回：
        变量的整数值
    """
    lg = LogConfig(name='L', period_in_ms=100)
    lg.add_variable(var, 'uint8_t')
    with SyncLogger(scf, lg) as log:
        for entry in log:
            return int(entry[1][var])
    return 0


def read_position(scf):
    """
    读取无人机当前位置（基于卡尔曼滤波器估计）
    
    参数：
        scf: SyncCrazyflie 对象（已连接的无人机）
    
    返回：
        (x, y, z) 位置元组（单位：米）
    """
    lg = LogConfig(name='Position', period_in_ms=100)
    lg.add_variable('kalman.stateX', 'float')
    lg.add_variable('kalman.stateY', 'float')
    lg.add_variable('kalman.stateZ', 'float')
    with SyncLogger(scf, lg) as log:
        for entry in log:
            data = entry[1]
            return data['kalman.stateX'], data['kalman.stateY'], data['kalman.stateZ']
    return 0.0, 0.0, 0.0


# =====================================================================
# 主函数：飞行流程
# =====================================================================
def main():
    # 1. 初始化无线电驱动（必须在连接前调用）
    cflib.crtp.init_drivers()

    # 2. 同步连接无人机（with 语句确保异常时也能正确断开）
    # rw_cache='./cache'：缓存参数和日志目录，加速重连
    with SyncCrazyflie(URI, cf=Crazyflie(rw_cache='./cache')) as scf:
        # 等待参数目录下发完成（连接后需要一点时间）
        time.sleep(0.5)

        # 3. 检查并解锁电机（Arming）
        # 读取 supervisor.info 状态位域（Crazyflie 2024 固件的安全监控器）
        info = read_log(scf, 'supervisor.info')
        
        # 检查是否锁定（bit 6 = 0x40），锁定后需要断电重启
        if info & 0x40:
            print('❌ System locked, please power cycle the drone')
            return
        
        # 检查是否已解锁（bit 1 = 0x02），未解锁则发送解锁请求
        if not (info & 0x02):
            # 发送解锁请求
            scf.cf.platform.send_arming_request(True)
            # 轮询等待解锁成功（最多 5 秒，每 0.2 秒检查一次）
            for _ in range(25):
                time.sleep(0.2)
                if read_log(scf, 'supervisor.info') & 0x02:
                    break
            else:
                # 循环正常结束（未 break），说明超时
                print('❌ Arm failed')
                return

        # 4. 启用高层 Commander（支持指定起飞/降落时间）
        scf.cf.param.set_value('commander.enHighLevel', '1')
        hlc = scf.cf.high_level_commander  # 获取高层 Commander 对象

        # 5. 起飞（2秒内上升到目标高度）
        hlc.takeoff(HEIGHT, 2.0)
        print(f'Takeoff to {HEIGHT}m')
        time.sleep(3)  # 等待起飞完成

        # 6. 悬停
        print(f'Hovering for {HOVER}s')
        time.sleep(HOVER)

        # 7. 圆形飞行环绕
        # 使用参数方程：x = center_x + radius * cos(theta), y = center_y + radius * sin(theta)
        center_x, center_y, _ = read_position(scf)
        time_per_point = CIRCLE_TIME / CIRCLE_POINTS
        
        print(f'Flying circle (radius={CIRCLE_RADIUS}m, {CIRCLE_POINTS} points, total {CIRCLE_TIME}s)')
        
        for i in range(CIRCLE_POINTS):
            theta = 2 * math.pi * i / CIRCLE_POINTS
            target_x = center_x + CIRCLE_RADIUS * math.cos(theta)
            target_y = center_y + CIRCLE_RADIUS * math.sin(theta)
            
            curr_x, curr_y, _ = read_position(scf)
            print(f'Circle point {i+1}/{CIRCLE_POINTS}: ({curr_x:.3f}, {curr_y:.3f}) → ({target_x:.3f}, {target_y:.3f})')
            
            hlc.go_to(target_x, target_y, HEIGHT, 0, time_per_point)
            time.sleep(time_per_point + 0.2)
        
        # 返回圆心
        curr_x, curr_y, _ = read_position(scf)
        print(f'Returning to center ({center_x:.3f}, {center_y:.3f})')
        hlc.go_to(center_x, center_y, HEIGHT, 0, time_per_point)
        time.sleep(time_per_point + 0.5)

        # 8. 悬停
        print(f'Hovering for {HOVER}s')
        time.sleep(HOVER)

        # 9. 缓慢降落（LAND_TIME秒内降落到地面）
        print(f'Landing slowly ({LAND_TIME}s)')
        hlc.land(0.0, LAND_TIME)
        time.sleep(LAND_TIME + 1)  # 等待降落完成（多等1秒确保安全）

        # 10. 锁定电机（飞行结束，防止意外启动）
        scf.cf.platform.send_arming_request(False)
        print('Flight complete')


# 程序入口
if __name__ == '__main__':
    main()