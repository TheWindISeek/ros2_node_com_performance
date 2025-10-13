#!/usr/bin/python3
"""
绘制不同执行器架构的性能对比热力图
"""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import subprocess
import re
import sys

def get_system_memory_mb():
    """获取系统总内存(MB)"""
    try:
        result = subprocess.run("free -m | grep 'Mem:' | awk '{print $2}'", 
                              shell=True, capture_output=True, text=True)
        return int(result.stdout.strip())
    except:
        return 16000  # 默认16GB

def parse_test_output(output_text):
    """
    解析测试输出文本，提取性能数据
    
    返回格式:
    {
        (pub_num, sub_num): {
            'case1': {'cpu': x, 'memory': y},
            'case2': {'cpu': x, 'memory': y},
            'case3': {'cpu': x, 'memory': y},
            'case4': {'cpu': x, 'memory': y}
        }
    }
    """
    data = {}
    
    # 按测试运行分割
    runs = output_text.strip().split('pub_num:')
    
    for run in runs[1:]:  # 跳过第一个空段
        lines = run.strip().split('\n')
        
        # 提取 pub_num 和 sub_num
        pub_num = int(lines[0].strip())
        sub_num_line = lines[1]
        sub_num = int(sub_num_line.split(':')[1].strip())
        
        key = (pub_num, sub_num)
        data[key] = {}
        
        # 提取每个case的数据
        current_case = None
        for line in lines:
            if 'case 1:' in line:
                current_case = 'case1'
            elif 'case 2:' in line:
                current_case = 'case2'
            elif 'case 3:' in line:
                current_case = 'case3'
            elif 'case 4:' in line:
                current_case = 'case4'
            elif line.startswith('cpu:') and current_case:
                # 解析 "cpu: 4.6 memory: 0.344..."
                parts = line.split('memory:')
                cpu_str = parts[0].replace('cpu:', '').strip()
                mem_str = parts[1].strip()
                
                cpu = float(cpu_str)
                memory = float(mem_str)
                
                data[key][current_case] = {
                    'cpu': cpu,
                    'memory': memory
                }
    
    return data

def plot_heatmap_comparison(data, metric='cpu'):
    """
    绘制热力图，展示不同配置和case下的性能
    
    Args:
        data: 解析后的数据字典
        metric: 'cpu' 或 'memory'
    """
    # 提取所有的配置组合
    configs = sorted(data.keys())
    cases = ['case1', 'case2', 'case3', 'case4']
    case_labels = [
        'C1: Standalone\n(Multi-process)',
        'C2: Multi-threaded\n(Single process)', 
        'C3: Dedicated\n(Single process)',
        'C4: Single-threaded\n(Single process)'
    ]
    
    # 准备数据矩阵
    matrix = []
    config_labels = []
    
    for config in configs:
        pub_num, sub_num = config
        config_labels.append(f'{pub_num}P+{sub_num}S')
        
        row = []
        for case in cases:
            if case in data[config]:
                value = data[config][case][metric]
                row.append(value)
            else:
                row.append(0)
        matrix.append(row)
    
    matrix = np.array(matrix)
    
    # 创建图形
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # 绘制热力图
    if metric == 'cpu':
        cmap = plt.cm.YlOrRd
        label = 'CPU Usage (%)'
        title = 'CPU Usage Comparison'
    else:
        cmap = plt.cm.Blues
        label = 'Memory Usage (%)'
        title = 'Memory Usage Comparison'
    
    im = ax.imshow(matrix, cmap=cmap, aspect='auto')
    
    # 设置坐标轴
    ax.set_xticks(np.arange(len(cases)))
    ax.set_yticks(np.arange(len(configs)))
    ax.set_xticklabels(case_labels, fontsize=10)
    ax.set_yticklabels(config_labels, fontsize=10)
    
    # 旋转x轴标签
    plt.setp(ax.get_xticklabels(), rotation=0, ha="center")
    
    # 在每个格子上标注数值
    for i in range(len(configs)):
        for j in range(len(cases)):
            value = matrix[i, j]
            if value > 0:
                # 根据背景颜色自动选择文本颜色
                text_color = 'white' if value > matrix.max() * 0.6 else 'black'
                text = ax.text(j, i, f'{value:.1f}',
                             ha="center", va="center", 
                             color=text_color, fontsize=11, fontweight='bold')
    
    # 添加颜色条
    cbar = ax.figure.colorbar(im, ax=ax)
    cbar.ax.set_ylabel(label, rotation=-90, va="bottom", fontsize=11)
    
    # 设置标题
    ax.set_title(f'{title}\n(Different Publisher/Subscriber Configurations)', 
                fontsize=14, fontweight='bold', pad=20)
    ax.set_xlabel('Executor Architecture', fontsize=12, fontweight='bold')
    ax.set_ylabel('Configuration (Publishers + Subscribers)', fontsize=12, fontweight='bold')
    
    # 添加网格线
    ax.set_xticks(np.arange(len(cases)+1)-.5, minor=True)
    ax.set_yticks(np.arange(len(configs)+1)-.5, minor=True)
    ax.grid(which="minor", color="gray", linestyle='-', linewidth=1)
    ax.tick_params(which="minor", size=0)
    
    plt.tight_layout()
    
    return fig

def plot_combined_comparison(data):
    """绘制综合对比图（CPU和Memory并排）"""
    total_memory_mb = get_system_memory_mb()
    
    # 提取所有的配置组合
    configs = sorted(data.keys())
    cases = ['case1', 'case2', 'case3', 'case4']
    case_labels = ['C1\nStandalone', 'C2\nMulti-thread', 'C3\nDedicated', 'C4\nSingle-thread']
    
    # 创建子图
    fig, axes = plt.subplots(2, 3, figsize=(20, 12))
    fig.suptitle('ROS2 Executor Architecture Performance Comparison\n' + 
                 f'Message: ~1KB @ 100Hz | System Memory: {total_memory_mb}MB ({total_memory_mb/1024:.1f}GB)',
                 fontsize=18, fontweight='bold', y=0.98)
    
    colors = ['#ff6b6b', '#4ecdc4', '#feca57', '#48dbfb']
    
    # 为每个配置绘制子图
    plot_idx = 0
    for config in configs:
        if plot_idx >= 6:  # 最多6个子图
            break
            
        pub_num, sub_num = config
        
        # CPU 子图
        row = plot_idx // 3
        col = plot_idx % 3
        ax = axes[row, col]
        
        x = np.arange(len(cases))
        width = 0.35
        
        # CPU数据
        cpu_values = [data[config].get(case, {}).get('cpu', 0) for case in cases]
        mem_values = [data[config].get(case, {}).get('memory', 0) for case in cases]
        
        # 绘制CPU柱状图
        bars1 = ax.bar(x - width/2, cpu_values, width, label='CPU (%)', color=colors)
        
        # 在同一个图上绘制Memory（使用第二个y轴）
        ax2 = ax.twinx()
        bars2 = ax2.bar(x + width/2, mem_values, width, label='Memory (%)', 
                       color='lightblue', alpha=0.7)
        
        # 标注数值
        for i, (bar, val) in enumerate(zip(bars1, cpu_values)):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{val:.1f}%',
                   ha='center', va='bottom', fontsize=8)
        
        for i, (bar, val) in enumerate(zip(bars2, mem_values)):
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height,
                    f'{val:.2f}%',
                    ha='center', va='bottom', fontsize=8)
        
        ax.set_xlabel('Case', fontsize=10)
        ax.set_ylabel('CPU Usage (%)', fontsize=10, color='darkred')
        ax2.set_ylabel('Memory Usage (%)', fontsize=10, color='darkblue')
        ax.set_title(f'{pub_num} Publisher(s) + {sub_num} Subscriber(s)', 
                    fontsize=11, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(case_labels, fontsize=9)
        ax.tick_params(axis='y', labelcolor='darkred')
        ax2.tick_params(axis='y', labelcolor='darkblue')
        ax.grid(axis='y', alpha=0.3, linestyle='--')
        
        # 图例
        ax.legend(loc='upper left', fontsize=8)
        ax2.legend(loc='upper right', fontsize=8)
        
        plot_idx += 1
    
    # 隐藏多余的子图
    for idx in range(plot_idx, 6):
        row = idx // 3
        col = idx % 3
        axes[row, col].axis('off')
    
    # 添加说明文本
    textstr = '\n'.join([
        'Case Descriptions:',
        '  C1 (Standalone):    Separate processes, inter-process communication (baseline)',
        '  C2 (Multi-thread):  Single process, MultiThreadedExecutor with thread pool',
        '  C3 (Dedicated):     Single process, each node has dedicated SingleThreadedExecutor',
        '  C4 (Single-thread): Single process, all nodes share one SingleThreadedExecutor'
    ])
    
    props = dict(boxstyle='round', facecolor='wheat', alpha=0.9, 
                edgecolor='black', linewidth=2)
    fig.text(0.5, 0.01, textstr, fontsize=11, verticalalignment='bottom',
             horizontalalignment='center', bbox=props, family='monospace')
    
    plt.tight_layout(rect=[0, 0.06, 1, 0.96])
    
    return fig

def main():
    print("=" * 80)
    print("ROS2 Executor Architecture Performance Comparison - Plotting")
    print("=" * 80)
    
    # 读取标准输入或文件
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'r') as f:
            input_text = f.read()
    else:
        print("\n请粘贴测试输出（按 Ctrl+D 结束输入）：")
        input_text = sys.stdin.read()
    
    # 解析数据
    print("\n正在解析测试数据...")
    data = parse_test_output(input_text)
    
    if not data:
        print("❌ 错误：未能从输入中提取有效数据")
        return 1
    
    print(f"✅ 成功解析 {len(data)} 个配置的数据")
    for config, cases in data.items():
        pub_num, sub_num = config
        print(f"  - {pub_num}P+{sub_num}S: {len(cases)} cases")
    
    # 绘制综合对比图
    print("\n生成综合对比图...")
    fig = plot_combined_comparison(data)
    output_file = 'res/executor_comparison_combined.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✅ 已保存: {output_file}")
    plt.close()
    
    # 绘制CPU热力图
    print("\n生成CPU热力图...")
    fig = plot_heatmap_comparison(data, metric='cpu')
    output_file = 'res/executor_comparison_cpu_heatmap.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✅ 已保存: {output_file}")
    plt.close()
    
    # 绘制Memory热力图
    print("\n生成Memory热力图...")
    fig = plot_heatmap_comparison(data, metric='memory')
    output_file = 'res/executor_comparison_memory_heatmap.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✅ 已保存: {output_file}")
    plt.close()
    
    print("\n" + "=" * 80)
    print("✅ 图表生成完成！")
    print("=" * 80)
    print("\n生成的图表：")
    print("  • executor_comparison_combined.png - 综合对比图 (所有配置)")
    print("  • executor_comparison_cpu_heatmap.png - CPU使用热力图")
    print("  • executor_comparison_memory_heatmap.png - 内存使用热力图")
    print("\n关键发现：")
    
    # 分析并打印关键发现
    for config, cases_data in sorted(data.items()):
        pub_num, sub_num = config
        print(f"\n  [{pub_num}P+{sub_num}S]:")
        
        # 找出最低CPU使用
        min_cpu_case = min(cases_data.items(), key=lambda x: x[1]['cpu'])
        print(f"    - 最低CPU: {min_cpu_case[0]} ({min_cpu_case[1]['cpu']:.1f}%)")
        
        # 找出最低内存使用
        min_mem_case = min(cases_data.items(), key=lambda x: x[1]['memory'])
        print(f"    - 最低内存: {min_mem_case[0]} ({min_mem_case[1]['memory']:.3f}%)")
        
        # C1 vs 最佳case的改善
        if 'case1' in cases_data:
            c1_cpu = cases_data['case1']['cpu']
            c1_mem = cases_data['case1']['memory']
            improvement_cpu = (c1_cpu - min_cpu_case[1]['cpu']) / c1_cpu * 100
            improvement_mem = (c1_mem - min_mem_case[1]['memory']) / c1_mem * 100
            print(f"    - CPU改善: {improvement_cpu:.1f}% (vs Standalone)")
            print(f"    - 内存改善: {improvement_mem:.1f}% (vs Standalone)")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())

