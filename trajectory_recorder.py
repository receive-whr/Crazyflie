# -*- coding: utf-8 -*-
"""
Crazyflie 无人机飞行轨迹记录与3D可视化工具

功能：
    1. 记录无人机飞行过程中的实时位置数据
    2. 生成3D飞行轨迹模型图
    3. 支持动态动画展示
    4. 导出轨迹数据为CSV文件

使用方法：
    1. 运行无人机飞行程序时自动记录轨迹
    2. 飞行完成后自动生成3D轨迹图
"""

import sys
import time
import csv
import threading
from datetime import datetime

try:
    import libusb_package
    import usb.backend.libusb1
    usb.backend.libusb1.get_backend(find_library=lambda x: libusb_package.get_library_path())
except Exception:
    pass

import cflib.crtp
from cflib.crazyflie import Crazyflie
from cflib.crazyflie.log import LogConfig
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie
from cflib.crazyflie.syncLogger import SyncLogger
import math


URI = 'radio://0/80/2M/E7E7E7E7E7'
HEIGHT = 0.5
HOVER = 3
LAND_TIME = 5
CIRCLE_RADIUS = 0.5
CIRCLE_POINTS = 12
CIRCLE_TIME = 6.0


class TrajectoryRecorder:
    """飞行轨迹记录器"""
    
    def __init__(self):
        self.trajectory = []
        self.recording = False
        self._lock = threading.Lock()
        self._start_time = None
    
    def start(self):
        """开始记录"""
        self.trajectory = []
        self.recording = True
        self._start_time = time.time()
        print('Trajectory recording started')
    
    def stop(self):
        """停止记录"""
        self.recording = False
        print(f'Trajectory recording stopped. Recorded {len(self.trajectory)} points')
    
    def add_point(self, x, y, z):
        """添加位置点"""
        if self.recording:
            elapsed = time.time() - self._start_time
            with self._lock:
                self.trajectory.append({
                    'time': elapsed,
                    'x': x,
                    'y': y,
                    'z': z
                })
    
    def save_csv(self, filename=None):
        """保存轨迹数据为CSV文件"""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'trajectory_{timestamp}.csv'
        
        with open(filename, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['time', 'x', 'y', 'z'])
            for point in self.trajectory:
                writer.writerow([point['time'], point['x'], point['y'], point['z']])
        
        print(f'Trajectory saved to {filename}')
        return filename
    
    def plot_3d(self, show_animation=True, save_image=True):
        """生成3D轨迹可视化"""
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d import Axes3D
        
        if not self.trajectory:
            print('No trajectory data to plot')
            return
        
        times = [p['time'] for p in self.trajectory]
        xs = [p['x'] for p in self.trajectory]
        ys = [p['y'] for p in self.trajectory]
        zs = [p['z'] for p in self.trajectory]
        
        fig = plt.figure(figsize=(12, 8))
        ax = fig.add_subplot(111, projection='3d')
        
        ax.plot(xs, ys, zs, '-b', linewidth=2, label='Flight Path')
        
        ax.scatter(xs[0], ys[0], zs[0], c='green', s=100, marker='o', label='Start')
        ax.scatter(xs[-1], ys[-1], zs[-1], c='red', s=100, marker='x', label='End')
        
        ax.scatter(0, 0, 0, c='gray', s=50, marker='^', label='Origin')
        
        ax.set_xlabel('X (m)')
        ax.set_ylabel('Y (m)')
        ax.set_zlabel('Z (m)')
        ax.set_title('Crazyflie 3D Flight Trajectory')
        
        ax.legend()
        ax.grid(True)
        
        max_range = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) / 2
        mid_x = (max(xs) + min(xs)) / 2
        mid_y = (max(ys) + min(ys)) / 2
        mid_z = (max(zs) + min(zs)) / 2
        ax.set_xlim(mid_x - max_range, mid_x + max_range)
        ax.set_ylim(mid_y - max_range, mid_y + max_range)
        ax.set_zlim(mid_z - max_range, mid_z + max_range)
        
        if save_image:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            img_filename = f'trajectory_3d_{timestamp}.png'
            plt.savefig(img_filename, dpi=150, bbox_inches='tight')
            print(f'3D trajectory image saved to {img_filename}')
        
        if show_animation:
            plt.show()
        
        plt.close()
    
    def plot_2d_projections(self, save_image=True):
        """生成2D投影图（XY、XZ、YZ平面）"""
        import matplotlib.pyplot as plt
        
        if not self.trajectory:
            print('No trajectory data to plot')
            return
        
        xs = [p['x'] for p in self.trajectory]
        ys = [p['y'] for p in self.trajectory]
        zs = [p['z'] for p in self.trajectory]
        
        fig, axes = plt.subplots(1, 3, figsize=(18, 5))
        
        axes[0].plot(xs, ys, '-b', linewidth=2)
        axes[0].scatter(xs[0], ys[0], c='green', s=50, label='Start')
        axes[0].scatter(xs[-1], ys[-1], c='red', s=50, label='End')
        axes[0].set_xlabel('X (m)')
        axes[0].set_ylabel('Y (m)')
        axes[0].set_title('XY Plane')
        axes[0].legend()
        axes[0].grid(True)
        axes[0].axis('equal')
        
        axes[1].plot(xs, zs, '-b', linewidth=2)
        axes[1].scatter(xs[0], zs[0], c='green', s=50, label='Start')
        axes[1].scatter(xs[-1], zs[-1], c='red', s=50, label='End')
        axes[1].set_xlabel('X (m)')
        axes[1].set_ylabel('Z (m)')
        axes[1].set_title('XZ Plane')
        axes[1].legend()
        axes[1].grid(True)
        
        axes[2].plot(ys, zs, '-b', linewidth=2)
        axes[2].scatter(ys[0], zs[0], c='green', s=50, label='Start')
        axes[2].scatter(ys[-1], zs[-1], c='red', s=50, label='End')
        axes[2].set_xlabel('Y (m)')
        axes[2].set_ylabel('Z (m)')
        axes[2].set_title('YZ Plane')
        axes[2].legend()
        axes[2].grid(True)
        
        if save_image:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            img_filename = f'trajectory_2d_{timestamp}.png'
            plt.savefig(img_filename, dpi=150, bbox_inches='tight')
            print(f'2D projections image saved to {img_filename}')
        
        plt.show()
        plt.close()


def read_log(scf, var):
    lg = LogConfig(name='L', period_in_ms=100)
    lg.add_variable(var, 'uint8_t')
    with SyncLogger(scf, lg) as log:
        for entry in log:
            return int(entry[1][var])
    return 0


def read_position(scf):
    lg = LogConfig(name='Position', period_in_ms=50)
    lg.add_variable('kalman.stateX', 'float')
    lg.add_variable('kalman.stateY', 'float')
    lg.add_variable('kalman.stateZ', 'float')
    with SyncLogger(scf, lg) as log:
        for entry in log:
            data = entry[1]
            return data['kalman.stateX'], data['kalman.stateY'], data['kalman.stateZ']
    return 0.0, 0.0, 0.0


def main():
    cflib.crtp.init_drivers()
    
    recorder = TrajectoryRecorder()
    
    with SyncCrazyflie(URI, cf=Crazyflie(rw_cache='./cache')) as scf:
        time.sleep(0.5)
        
        info = read_log(scf, 'supervisor.info')
        if info & 0x40:
            print('System locked, please power cycle the drone')
            return
        
        if not (info & 0x02):
            scf.cf.platform.send_arming_request(True)
            for _ in range(25):
                time.sleep(0.2)
                if read_log(scf, 'supervisor.info') & 0x02:
                    break
            else:
                print('Arm failed')
                return
        
        scf.cf.param.set_value('commander.enHighLevel', '1')
        hlc = scf.cf.high_level_commander
        
        recorder.start()
        
        def record_loop():
            while recorder.recording:
                try:
                    x, y, z = read_position(scf)
                    recorder.add_point(x, y, z)
                except Exception:
                    pass
                time.sleep(0.05)
        
        record_thread = threading.Thread(target=record_loop)
        record_thread.daemon = True
        record_thread.start()
        
        hlc.takeoff(HEIGHT, 2.0)
        print(f'Takeoff to {HEIGHT}m')
        time.sleep(3)
        
        print(f'Hovering for {HOVER}s')
        time.sleep(HOVER)
        
        center_x, center_y, _ = read_position(scf)
        time_per_point = CIRCLE_TIME / CIRCLE_POINTS
        
        print(f'Flying circle (radius={CIRCLE_RADIUS}m, {CIRCLE_POINTS} points, total {CIRCLE_TIME}s)')
        
        for i in range(CIRCLE_POINTS):
            theta = 2 * math.pi * i / CIRCLE_POINTS
            target_x = center_x + CIRCLE_RADIUS * math.cos(theta)
            target_y = center_y + CIRCLE_RADIUS * math.sin(theta)
            hlc.go_to(target_x, target_y, HEIGHT, 0, time_per_point)
            time.sleep(time_per_point + 0.2)
        
        print(f'Returning to center')
        hlc.go_to(center_x, center_y, HEIGHT, 0, time_per_point)
        time.sleep(time_per_point + 0.5)
        
        print(f'Hovering for {HOVER}s')
        time.sleep(HOVER)
        
        print(f'Landing slowly ({LAND_TIME}s)')
        hlc.land(0.0, LAND_TIME)
        time.sleep(LAND_TIME + 1)
        
        recorder.stop()
        scf.cf.platform.send_arming_request(False)
        print('Flight complete')
    
    recorder.save_csv()
    recorder.plot_3d(show_animation=True, save_image=True)
    recorder.plot_2d_projections(save_image=True)


if __name__ == '__main__':
    main()