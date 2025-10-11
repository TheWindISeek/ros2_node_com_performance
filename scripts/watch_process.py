#!/usr/bin/python3
"""
实时监控ROS2进程的CPU和内存使用率
支持ps和psutil两种监控方式
"""
import subprocess
import time
import sys
import os
import json
import argparse
import psutil
from datetime import datetime

def get_pid_by_name(process_name):
    """
    根据进程名查找PID
    
    参数:
        process_name: 进程名（如 composed_npub_nsub）
    
    返回:
        PID列表（只返回实际的ROS2进程，过滤python/launch/sh进程）
    """
    # 使用-f选项匹配完整命令行
    cmd = f"pgrep -f {process_name}"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    pids = []
    if result.stdout:
        for line in result.stdout.strip().split('\n'):
            if line:
                pid = int(line)
                # 检查这个PID是不是python/ros2/sh等辅助进程
                check_cmd = f"ps -p {pid} -o comm --no-headers"
                check_result = subprocess.run(check_cmd, shell=True, capture_output=True, text=True)
                comm = check_result.stdout.strip()
                
                # 只保留真正的ROS2节点进程
                excluded = ['python3', 'python', 'ros2', 'sh', 'bash']
                if comm and comm not in excluded:
                    pids.append(pid)
    
    return pids

def find_ros2_processes():
    """查找ROS2相关进程（过滤掉python3/ros2 launch进程）"""
    cmd = "ps aux | grep -E '(standalone_publisher|standalone_subscriber|composed_npub_nsub)' | grep -v grep | grep -v python | grep -v 'ros2 launch'"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    processes = []
    for line in result.stdout.strip().split('\n'):
        if line:
            parts = line.split()
            if len(parts) >= 11:
                # 提取程序名（不要完整路径）
                full_cmd = parts[10]
                program = full_cmd.split('/')[-1]
                
                processes.append({
                    'pid': parts[1],
                    'cpu': parts[2],
                    'mem': parts[3],
                    'vsz': parts[4],
                    'rss': parts[5],
                    'stat': parts[7],
                    'program': program
                })
    return processes

def watch_processes(interval=1.0, show_header_every=20):
    """
    持续监控进程
    
    参数:
        interval: 刷新间隔（秒）
        show_header_every: 每N行显示一次表头
    """
    print("🔍 ROS2进程实时监控")
    print("按 Ctrl+C 停止")
    print("=" * 80)
    
    iteration = 0
    
    try:
        while True:
            # 定期显示表头
            if iteration % show_header_every == 0:
                print(f"\n{'PID':<8} {'PROGRAM':<25} {'%CPU':<8} {'%MEM':<8} {'RSS(MB)':<10} {'STAT':<6}")
                print("-" * 80)
            
            # 查找进程
            processes = find_ros2_processes()
            
            if not processes:
                print("No ROS2 processes found...", end='\r')
            else:
                for p in processes:
                    rss_mb = int(p['rss']) / 1024  # KB to MB
                    print(f"{p['pid']:<8} {p['program']:<25} {p['cpu']:<8} {p['mem']:<8} {rss_mb:<10.1f} {p['stat']:<6}")
            
            iteration += 1
            time.sleep(interval)
            
    except KeyboardInterrupt:
        print("\n\n✅ 监控已停止")

def monitor_specific_pids(pids, interval=1.0):
    """
    监控指定PID的进程
    
    参数:
        pids: PID列表
        interval: 刷新间隔
    """
    pid_str = ",".join(map(str, pids))
    
    print(f"🔍 监控进程: {pid_str}")
    print("按 Ctrl+C 停止")
    print("=" * 80)
    
    iteration = 0
    
    try:
        while True:
            # 显示表头
            if iteration % 20 == 0:
                print(f"\n{'TIME':<10} {'PID':<8} {'PROGRAM':<25} {'%CPU':<8} {'%MEM':<8} {'RSS(MB)':<10}")
                print("-" * 80)
            
            # 获取当前时间
            current_time = time.strftime("%H:%M:%S")
            
            # 使用ps命令
            cmd = f"ps -p {pid_str} -o pid,%cpu,%mem,rss,comm --no-headers"
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if result.stdout:
                for line in result.stdout.strip().split('\n'):
                    parts = line.split()
                    if len(parts) >= 5:
                        pid = parts[0]
                        cpu = parts[1]
                        mem = parts[2]
                        rss_mb = int(parts[3]) / 1024  # KB to MB
                        program = parts[4]
                        
                        print(f"{current_time:<10} {pid:<8} {program:<25} {cpu:<8} {mem:<8} {rss_mb:<10.1f}")
            else:
                print(f"{current_time:<10} 进程已退出")
                break
            
            iteration += 1
            time.sleep(interval)
            
    except KeyboardInterrupt:
        print("\n\n✅ 监控已停止")

def top_style_monitor(interval=1.0):
    """
    使用top命令风格的监控
    批处理模式，只显示ROS2进程
    """
    print("🔍 Top风格监控（仅ROS2进程）")
    print("按 Ctrl+C 停止")
    print("=" * 80)
    
    try:
        while True:
            # 清屏
            os.system('clear')
            
            print("=" * 80)
            print(f"ROS2 Processes Monitor - {time.strftime('%Y-%m-%d %H:%M:%S')}")
            print("=" * 80)
            
            # 使用ps获取ROS2进程
            cmd = """ps aux | grep -E '(standalone_publisher|standalone_subscriber|composed_npub_nsub)' | grep -v grep | awk '{printf "%-8s %-25s %6s%% %6s%% %10.1fMB %6s\\n", $2, substr($11,1,25), $3, $4, $6/1024, $8}'"""
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            print(f"\n{'PID':<8} {'PROGRAM':<25} {'%CPU':<8} {'%MEM':<8} {'RSS':<12} {'STAT':<6}")
            print("-" * 80)
            
            if result.stdout:
                print(result.stdout)
            else:
                print("No ROS2 processes running")
            
            print("\n按 Ctrl+C 停止...")
            time.sleep(interval)
            
    except KeyboardInterrupt:
        os.system('clear')
        print("✅ 监控已停止")

def monitor_with_ps(pids, duration=30, interval=1.0, save_json=True):
    """
    使用ps命令监控进程
    
    参数:
        pids: PID列表
        duration: 监控时长
        interval: 采样间隔
        save_json: 是否保存结果到JSON
    
    返回:
        监控结果数据
    """
    pid_str = ",".join(map(str, pids))
    samples = int(duration / interval)
    
    print(f"批处理监控 (ps模式) PIDs: {pid_str}")
    print(f"时长: {duration}秒, 间隔: {interval}秒, 采样数: {samples}")
    print("=" * 80)
    print(f"{'#':<5} {'TIME':<10} {'PID':<8} {'PROGRAM':<20} {'%CPU':<8} {'%MEM':<8} {'RSS(MB)':<10}")
    print("-" * 80)
    
    # 数据收集
    cpu_sum = 0.0
    mem_sum = 0.0
    valid_samples = 0
    timeseries_data = {}
    
    for i in range(samples):
        current_time = time.strftime("%H:%M:%S")
        timestamp = time.time()
        
        cmd = f"ps -p {pid_str} -o pid,%cpu,%mem,rss,comm --no-headers"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.stdout:
            sample_cpu = 0.0
            sample_mem = 0.0
            
            for line in result.stdout.strip().split('\n'):
                parts = line.split()
                if len(parts) >= 5:
                    pid = int(parts[0])
                    cpu = float(parts[1])
                    mem = float(parts[2])
                    rss_mb = int(parts[3]) / 1024
                    program = parts[4]
                    
                    sample_cpu += cpu
                    sample_mem += rss_mb
                    
                    # 保存时间序列数据
                    if pid not in timeseries_data:
                        timeseries_data[pid] = {
                            'pid': pid,
                            'name': program,
                            'cpu_percent': [],
                            'memory_mb': [],
                            'memory_percent': [],
                            'timestamps': []
                        }
                    
                    timeseries_data[pid]['cpu_percent'].append(round(cpu, 2))
                    timeseries_data[pid]['memory_mb'].append(round(rss_mb, 2))
                    timeseries_data[pid]['memory_percent'].append(round(mem, 2))
                    timeseries_data[pid]['timestamps'].append(round(i * interval, 2))
                    
                    print(f"{i+1:<5} {current_time:<10} {pid:<8} {program:<20} {cpu:<8} {mem:<8} {rss_mb:<10.1f}")
            
            cpu_sum += sample_cpu
            mem_sum += sample_mem
            valid_samples += 1
        else:
            print(f"{i+1:<5} {current_time:<10} 进程已退出")
            break
        
        time.sleep(interval)
    
    # 计算统计
    result_data = {
        'method': 'ps',
        'pids': pids,
        'duration': duration,
        'interval': interval,
        'samples': valid_samples,
        'summary': {},
        'processes': timeseries_data
    }
    
    if valid_samples > 0:
        avg_cpu = cpu_sum / valid_samples
        avg_mem = mem_sum / valid_samples
        result_data['summary'] = {
            'avg_cpu': round(avg_cpu, 2),
            'avg_mem': round(avg_mem, 2)
        }
    
    # 输出平均值
    print("=" * 80)
    if valid_samples > 0:
        print(f"Summary: avg_cpu={avg_cpu:.2f}% avg_mem={avg_mem:.2f}MB samples={valid_samples}")
    
    return result_data

def monitor_with_psutil(pids, duration=30, interval=1.0, save_json=True):
    """
    使用psutil监控进程
    
    参数:
        pids: PID列表
        duration: 监控时长
        interval: 采样间隔
        save_json: 是否保存结果到JSON
    
    返回:
        监控结果数据
    """
    print(f"批处理监控 (psutil模式) PIDs: {pids}")
    print(f"时长: {duration}秒, 间隔: {interval}秒, 采样数: {int(duration/interval)}")
    print("=" * 80)
    print(f"{'#':<5} {'TIME':<10} {'PID':<8} {'PROGRAM':<20} {'%CPU':<8} {'MEM(MB)':<10} {'Threads':<8}")
    print("-" * 80)
    
    # 获取进程对象
    processes = []
    for pid in pids:
        try:
            p = psutil.Process(pid)
            processes.append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            print(f"⚠️  无法访问进程 {pid}")
    
    if not processes:
        return None
    
    # 初始化CPU监控
    for p in processes:
        try:
            p.cpu_percent()
        except:
            pass
    
    time.sleep(0.5)
    
    # 数据收集
    cpu_sum = 0.0
    mem_sum = 0.0
    valid_samples = 0
    timeseries_data = {}
    
    samples = int(duration / interval)
    
    for i in range(samples):
        current_time = time.strftime("%H:%M:%S")
        sample_cpu = 0.0
        sample_mem = 0.0
        
        for p in processes:
            try:
                cpu = p.cpu_percent(interval=interval)
                mem_info = p.memory_info()
                mem_mb = mem_info.rss / 1024 / 1024
                threads = p.num_threads()
                program = p.name()
                pid = p.pid
                
                sample_cpu += cpu
                sample_mem += mem_mb
                
                # 保存时间序列数据
                if pid not in timeseries_data:
                    timeseries_data[pid] = {
                        'pid': pid,
                        'name': program,
                        'cpu_percent': [],
                        'memory_mb': [],
                        'threads': [],
                        'timestamps': []
                    }
                
                timeseries_data[pid]['cpu_percent'].append(round(cpu, 2))
                timeseries_data[pid]['memory_mb'].append(round(mem_mb, 2))
                timeseries_data[pid]['threads'].append(threads)
                timeseries_data[pid]['timestamps'].append(round(i * interval, 2))
                
                print(f"{i+1:<5} {current_time:<10} {pid:<8} {program:<20} {cpu:<8.2f} {mem_mb:<10.1f} {threads:<8}")
                
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                print(f"{i+1:<5} {current_time:<10} PID {p.pid} 进程已退出")
                break
        
        cpu_sum += sample_cpu
        mem_sum += sample_mem
        valid_samples += 1
    
    # 计算统计
    result_data = {
        'method': 'psutil',
        'pids': pids,
        'duration': duration,
        'interval': interval,
        'samples': valid_samples,
        'summary': {},
        'processes': timeseries_data
    }
    
    if valid_samples > 0:
        avg_cpu = cpu_sum / valid_samples
        avg_mem = mem_sum / valid_samples
        result_data['summary'] = {
            'avg_cpu': round(avg_cpu, 2),
            'avg_mem': round(avg_mem, 2)
        }
    
    # 输出平均值
    print("=" * 80)
    if valid_samples > 0:
        print(f"Summary: avg_cpu={avg_cpu:.2f}% avg_mem={avg_mem:.2f}MB samples={valid_samples}")
    
    return result_data

def save_to_json(data, process_name):
    """
    保存监控结果到JSON文件
    
    参数:
        data: 监控数据
        process_name: 进程名
    """
    # 创建res目录
    res_dir = "res"
    if not os.path.exists(res_dir):
        os.makedirs(res_dir)
    
    # 生成文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"watch_{process_name}_{timestamp}.json"
    filepath = os.path.join(res_dir, filename)
    
    # 保存
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"✅ 结果已保存: {filepath}")
    return filepath

def main():
    # 创建参数解析器
    parser = argparse.ArgumentParser(
        description='ROS2进程监控工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 默认监控 composed_npub_nsub，30秒，保存JSON
  python %(prog)s
  
  # 监控10秒，0.5秒间隔
  python %(prog)s -d 10 -i 0.5
  
  # 监控指定进程名
  python %(prog)s -n standalone_publisher -d 10
  
  # 手动指定PID
  python %(prog)s --pid 12345,12346 -d 20
  
  # 使用psutil模式（更详细）
  python %(prog)s -d 10 --method psutil
  
  # 不保存JSON
  python %(prog)s -d 10 --no-save
        """
    )
    
    # 基本参数
    parser.add_argument('-d', '--duration', type=int, default=30,
                        help='监控时长（秒）(默认: 30)')
    parser.add_argument('-i', '--interval', type=float, default=1.0,
                        help='采样间隔（秒）(默认: 1.0)')
    
    # 进程选择
    parser.add_argument('-n', '--name', type=str, default='composed_npub_nsub',
                        help='进程名（默认: composed_npub_nsub）')
    parser.add_argument('--pid', type=str, default=None,
                        help='手动指定PID（逗号分隔），例如: 12345,12346')
    
    # 监控方式
    parser.add_argument('-m', '--method', type=str, default='ps', choices=['ps', 'psutil'],
                        help='监控方式: ps=使用ps命令, psutil=使用psutil库 (默认: ps)')
    
    # 输出控制
    parser.add_argument('--no-save', action='store_true',
                        help='不保存结果到JSON文件')
    
    args = parser.parse_args()
    
    # 获取PID
    if args.pid:
        # 手动指定PID
        pids = [int(p.strip()) for p in args.pid.split(',')]
        process_name = f"pid_{args.pid}"
        print(f"✅ 使用指定PID: {pids}")
    else:
        # 通过进程名查找
        process_name = args.name
        pids = get_pid_by_name(process_name)
        
        if not pids:
            print(f"❌ 未找到进程: {process_name}")
            print(f"\n可用的ROS2进程:")
            procs = find_ros2_processes()
            if procs:
                for p in procs:
                    print(f"  - {p['program']} (PID: {p['pid']})")
            else:
                print("  (无运行中的ROS2进程)")
            sys.exit(1)
        
        print(f"✅ 找到进程 '{process_name}': PID {pids}")
    
    # 执行监控
    if args.method == 'ps':
        result_data = monitor_with_ps(pids, args.duration, args.interval, not args.no_save)
    else:
        result_data = monitor_with_psutil(pids, args.duration, args.interval, not args.no_save)
    
    # 保存到JSON
    if result_data and not args.no_save:
        save_to_json(result_data, process_name)
    
    print("✅ 监控完成")

if __name__ == '__main__':
    main()

