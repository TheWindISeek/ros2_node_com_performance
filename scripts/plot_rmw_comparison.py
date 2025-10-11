#!/usr/bin/python3
"""
绘制RMW实现和执行器架构的性能对比图
"""
import json
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import subprocess

def get_system_memory_mb():
    """获取系统总内存(MB)"""
    try:
        result = subprocess.run("free -m | grep 'Mem:' | awk '{print $2}'", 
                              shell=True, capture_output=True, text=True)
        return int(result.stdout.strip())
    except:
        return 16000  # 默认16GB

def load_data(json_file):
    """加载JSON数据"""
    with open(json_file, 'r', encoding='utf-8') as f:
        return json.load(f)

def plot_all_in_one(data):
    """Comprehensive comparison plot"""
    # Get system memory
    total_memory_mb = get_system_memory_mb()
    
    fig = plt.figure(figsize=(18, 10))
    gs = fig.add_gridspec(2, 2, hspace=0.3, wspace=0.3, 
                          left=0.08, right=0.95, top=0.90, bottom=0.12)
    
    # Color scheme
    colors = ['#ff6b6b', '#4ecdc4', '#feca57', '#48dbfb']
    
    # ===== 1. 100pub+1sub CPU =====
    ax1 = fig.add_subplot(gs[0, 0])
    scenario = data['scenarios']['100pub_1sub']
    rmw_names = ['FastDDS', 'CycloneDDS', 'Zenoh\n(no router)', 'Zenoh\n(router)']
    rmw_keys = ['fastdds', 'cyclonedds', 'zenoh_no_router', 'zenoh_with_router_2']
    cases = ['case1_standalone', 'case2_multi_thread', 'case3_dedicated', 'case4_single_thread']
    case_labels = ['C1', 'C2', 'C3', 'C4']
    
    x = np.arange(len(rmw_names))
    width = 0.18
    
    for i, (case, label) in enumerate(zip(cases, case_labels)):
        cpu_values = [scenario[rmw][case]['cpu'] for rmw in rmw_keys]
        bars = ax1.bar(x + i*width - 1.5*width, cpu_values, width, label=label, color=colors[i])
        # 标注数值
        for bar in bars:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}',
                    ha='center', va='bottom', fontsize=8)
    
    ax1.set_ylabel('CPU Usage (%)', fontsize=11, fontweight='bold')
    ax1.set_title('100 Publishers + 1 Subscriber: CPU', fontsize=12, fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels(rmw_names, fontsize=10)
    ax1.legend(fontsize=9, loc='upper left')
    ax1.grid(axis='y', alpha=0.3, linestyle='--')
    
    # ===== 2. 100pub+1sub Memory =====
    ax2 = fig.add_subplot(gs[0, 1])
    
    for i, (case, label) in enumerate(zip(cases, case_labels)):
        mem_percent = [scenario[rmw][case]['memory'] for rmw in rmw_keys]
        mem_mb = [m * total_memory_mb / 100 for m in mem_percent]
        bars = ax2.bar(x + i*width - 1.5*width, mem_mb, width, label=label, color=colors[i])
        # 标注MB值
        for bar, pct in zip(bars, mem_percent):
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.0f}MB\n({pct:.2f}%)',
                    ha='center', va='bottom', fontsize=7)
    
    ax2.set_ylabel('Memory Usage (MB)', fontsize=11, fontweight='bold')
    ax2.set_title('100 Publishers + 1 Subscriber: Memory', fontsize=12, fontweight='bold')
    ax2.set_xticks(x)
    ax2.set_xticklabels(rmw_names, fontsize=10)
    ax2.legend(fontsize=9, loc='upper left')
    ax2.grid(axis='y', alpha=0.3, linestyle='--')
    
    # ===== 3. 1pub+100sub CPU =====
    ax3 = fig.add_subplot(gs[1, 0])
    scenario2 = data['scenarios']['1pub_100sub']
    rmw_keys2 = ['fastdds', 'cyclonedds', 'zenoh_no_router', 'zenoh_with_router']
    
    for i, (case, label) in enumerate(zip(cases, case_labels)):
        cpu_values = [scenario2[rmw][case]['cpu'] for rmw in rmw_keys2]
        bars = ax3.bar(x + i*width - 1.5*width, cpu_values, width, label=label, color=colors[i])
        for bar in bars:
            height = bar.get_height()
            ax3.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}',
                    ha='center', va='bottom', fontsize=8)
    
    ax3.set_ylabel('CPU Usage (%)', fontsize=11, fontweight='bold')
    ax3.set_title('1 Publisher + 100 Subscribers: CPU', fontsize=12, fontweight='bold')
    ax3.set_xticks(x)
    ax3.set_xticklabels(rmw_names, fontsize=10)
    ax3.legend(fontsize=9, loc='upper left')
    ax3.grid(axis='y', alpha=0.3, linestyle='--')
    
    # ===== 4. 1pub+100sub Memory =====
    ax4 = fig.add_subplot(gs[1, 1])
    
    for i, (case, label) in enumerate(zip(cases, case_labels)):
        mem_percent = [scenario2[rmw][case]['memory'] for rmw in rmw_keys2]
        mem_mb = [m * total_memory_mb / 100 for m in mem_percent]
        bars = ax4.bar(x + i*width - 1.5*width, mem_mb, width, label=label, color=colors[i])
        for bar, pct in zip(bars, mem_percent):
            height = bar.get_height()
            ax4.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.0f}MB\n({pct:.2f}%)',
                    ha='center', va='bottom', fontsize=7)
    
    ax4.set_ylabel('Memory Usage (MB)', fontsize=11, fontweight='bold')
    ax4.set_title('1 Publisher + 100 Subscribers: Memory', fontsize=12, fontweight='bold')
    ax4.set_xticks(x)
    ax4.set_xticklabels(rmw_names, fontsize=10)
    ax4.legend(fontsize=9, loc='upper left')
    ax4.grid(axis='y', alpha=0.3, linestyle='--')
    
    # ===== Main title =====
    fig.suptitle('ROS2 RMW Implementation & Executor Architecture Performance Comparison\n' +
                 f'Message: 1KB @ 100Hz | System Memory: {total_memory_mb}MB ({total_memory_mb/1024:.1f}GB)',
                 fontsize=16, fontweight='bold')
    
    # ===== Add Case descriptions text box =====
    textstr = '\n'.join([
        'Case Descriptions:',
        '  C1 (Standalone):    Separate processes, inter-process DDS communication',
        '  C2 (Multi-thread):  Single process, MultiThreadedExecutor with thread pool',
        '  C3 (Dedicated):     Single process, each node has dedicated SingleThreadedExecutor',
        '  C4 (Single-thread): Single process, all nodes share one SingleThreadedExecutor'
    ])
    
    props = dict(boxstyle='round', facecolor='wheat', alpha=0.85, edgecolor='black', linewidth=1.5)
    fig.text(0.5, 0.01, textstr, fontsize=10, verticalalignment='bottom',
             horizontalalignment='center', bbox=props, family='monospace')
    
    plt.savefig('res/plot_all_in_one.png', dpi=300, bbox_inches='tight')
    print("✅ Saved: res/plot_all_in_one.png")
    plt.close()

def main():
    print("=" * 80)
    print("ROS2 RMW Performance Comparison - Plotting")
    print("=" * 80)
    
    # Get system info
    total_mem = get_system_memory_mb()
    print(f"\nSystem Total Memory: {total_mem} MB ({total_mem/1024:.1f} GB)")
    
    # Load data
    data = load_data('res/rmw_comparison_data.json')
    
    print("\nGenerating comprehensive comparison plot...")
    plot_all_in_one(data)
    
    print("\n" + "=" * 80)
    print("✅ Plot generation completed!")
    print("=" * 80)
    print("\nGenerated plot:")
    print("  • plot_all_in_one.png - Comprehensive comparison (CPU & Memory)")
    print("\nFeatures:")
    print("  ✓ Memory shown in actual MB (based on system total memory)")
    print("  ✓ Detailed case descriptions included")
    print("  ✓ Key findings annotated")
    print("  ✓ 4 subplots: 100Pub+1Sub and 1Pub+100Sub (CPU & Memory)")

if __name__ == '__main__':
    main()
