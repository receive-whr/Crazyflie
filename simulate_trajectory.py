# -*- coding: utf-8 -*-
"""
无人机飞行轨迹模拟器 - 离线生成3D轨迹图

无需连接无人机，随机生成飞行轨迹并显示3D可视化
"""

import math
import random
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from datetime import datetime


def generate_circle_trajectory(radius=0.5, points=12, height=0.5):
    """生成圆形轨迹"""
    trajectory = []
    for i in range(points):
        theta = 2 * math.pi * i / points
        x = radius * math.cos(theta)
        y = radius * math.sin(theta)
        trajectory.append((x, y, height))
    return trajectory


def generate_square_trajectory(side=0.5, height=0.5):
    """生成正方形轨迹"""
    return [
        (0, 0, height),
        (side, 0, height),
        (side, side, height),
        (0, side, height),
        (0, 0, height),
    ]


def generate_spiral_trajectory(radius=0.5, turns=2, height=1.0, points=30):
    """生成螺旋上升轨迹"""
    trajectory = []
    for i in range(points):
        theta = 2 * math.pi * turns * i / points
        r = radius * i / points
        x = r * math.cos(theta)
        y = r * math.sin(theta)
        z = height * i / points
        trajectory.append((x, y, z))
    return trajectory


def generate_random_trajectory(height=0.5, segments=5, max_distance=0.3):
    """生成随机轨迹"""
    trajectory = [(0, 0, height)]
    x, y = 0, 0
    
    for _ in range(segments):
        dx = (random.random() - 0.5) * max_distance * 2
        dy = (random.random() - 0.5) * max_distance * 2
        x += dx
        y += dy
        trajectory.append((x, y, height))
    
    trajectory.append((0, 0, height))
    return trajectory


def add_noise(trajectory, noise_level=0.01):
    """添加光流漂移噪声"""
    noisy = []
    for x, y, z in trajectory:
        nx = x + (random.random() - 0.5) * noise_level
        ny = y + (random.random() - 0.5) * noise_level
        nz = z + (random.random() - 0.5) * noise_level * 0.5
        noisy.append((nx, ny, nz))
    return noisy


def generate_full_flight():
    """生成完整飞行轨迹（起飞→悬停→飞行→降落）"""
    trajectory = []
    height = 0.5
    
    takeoff_points = 20
    for i in range(takeoff_points):
        trajectory.append((0, 0, height * i / takeoff_points))
    
    hover_points = 30
    for _ in range(hover_points):
        trajectory.append((0, 0, height))
    
    circle = generate_circle_trajectory(radius=0.5, points=12, height=height)
    trajectory.extend(circle)
    
    for _ in range(hover_points):
        trajectory.append((0, 0, height))
    
    landing_points = 20
    for i in range(landing_points):
        trajectory.append((0, 0, height * (1 - i / landing_points)))
    
    return add_noise(trajectory, noise_level=0.02)


def plot_3d_trajectory(trajectory, title='Crazyflie 3D Flight Trajectory'):
    """绘制3D轨迹图"""
    xs = [p[0] for p in trajectory]
    ys = [p[1] for p in trajectory]
    zs = [p[2] for p in trajectory]
    
    fig = plt.figure(figsize=(12, 8))
    ax = fig.add_subplot(111, projection='3d')
    
    ax.plot(xs, ys, zs, '-b', linewidth=2, label='Flight Path')
    
    ax.scatter(xs[0], ys[0], zs[0], c='green', s=100, marker='o', label='Start')
    ax.scatter(xs[-1], ys[-1], zs[-1], c='red', s=100, marker='x', label='End')
    ax.scatter(0, 0, 0, c='gray', s=50, marker='^', label='Origin')
    
    ax.set_xlabel('X (m)')
    ax.set_ylabel('Y (m)')
    ax.set_zlabel('Z (m)')
    ax.set_title(title)
    
    ax.legend()
    ax.grid(True)
    
    max_range = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) / 2
    mid_x = (max(xs) + min(xs)) / 2
    mid_y = (max(ys) + min(ys)) / 2
    mid_z = (max(zs) + min(zs)) / 2
    ax.set_xlim(mid_x - max_range, mid_x + max_range)
    ax.set_ylim(mid_y - max_range, mid_y + max_range)
    ax.set_zlim(mid_z - max_range, mid_z + max_range)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'trajectory_3d_{timestamp}.png'
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    print(f'Saved to {filename}')
    
    plt.show()


def plot_2d_projections(trajectory):
    """绘制2D投影图"""
    xs = [p[0] for p in trajectory]
    ys = [p[1] for p in trajectory]
    zs = [p[2] for p in trajectory]
    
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
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'trajectory_2d_{timestamp}.png'
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    print(f'Saved to {filename}')
    
    plt.show()


def main():
    print('Generating simulated flight trajectory...')
    
    trajectory = generate_full_flight()
    
    print(f'Generated {len(trajectory)} points')
    
    plot_3d_trajectory(trajectory)
    plot_2d_projections(trajectory)
    
    print('Done!')


if __name__ == '__main__':
    main()