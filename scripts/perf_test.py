#!/usr/bin/python3
"""
使用 perf 工具进行深度性能分析
支持三种测试场景:
  1: standalone publisher + standalone subscriber
  2: composed nodes with multi-threaded executor
  3: composed nodes with dedicated executors
"""
import sys
import time
import subprocess
import psutil
import json
import os
from datetime import datetime
from my_utils import *

def get_process_tree_pids(parent_pid):
    """
    获取进程树中所有进程的PID
    
    参数:
        parent_pid: 父进程PID
    
    返回:
        所有子进程和父进程的PID列表
    """
    pids = [parent_pid]
    try:
        parent = psutil.Process(parent_pid)
        children = parent.children(recursive=True)
        for child in children:
            pids.append(child.pid)
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass
    return pids

def get_cpu_info():
    """
    获取CPU信息（频率和核心数）
    
    返回:
        (cpu_mhz, cpu_cores)
    """
    try:
        # 读取CPU信息
        with open('/proc/cpuinfo', 'r') as f:
            lines = f.readlines()
        
        cpu_mhz = None
        cpu_cores = 0
        
        for line in lines:
            if 'cpu MHz' in line and cpu_mhz is None:
                cpu_mhz = float(line.split(':')[1].strip())
            if 'processor' in line:
                cpu_cores += 1
        
        return cpu_mhz, cpu_cores
    except:
        # 默认值
        return 2500.0, 4

def parse_perf_cycles(perf_output):
    """
    从perf输出中解析cycles数值
    
    返回:
        cycles数值，如果解析失败返回None
    """
    if not perf_output:
        return None
    
    import re
    # 匹配 cycles 行，例如: "11,530,268,278      cycles"
    match = re.search(r'([\d,]+)\s+cycles', perf_output)
    if match:
        cycles_str = match.group(1).replace(',', '')
        return int(cycles_str)
    return None

def calculate_cpu_utilization(cycles, duration, cpu_mhz=None, cpu_cores=None):
    """
    将cycles转换为CPU利用率
    
    参数:
        cycles: CPU周期数
        duration: 测试时长（秒）
        cpu_mhz: CPU频率（MHz），如果为None则自动获取
        cpu_cores: CPU核心数，如果为None则自动获取
    
    返回:
        (utilization_percent, details_dict)
    """
    if cycles is None:
        return None, None
    
    # 获取CPU信息
    if cpu_mhz is None or cpu_cores is None:
        cpu_mhz, cpu_cores = get_cpu_info()
    
    # 计算理论最大cycles
    # CPU频率 (MHz) × 1,000,000 = cycles/秒
    # 理论最大 = frequency × duration × cores
    cpu_hz = cpu_mhz * 1_000_000
    theoretical_max_cycles = cpu_hz * duration * cpu_cores
    
    # 计算利用率
    utilization = (cycles / theoretical_max_cycles) * 100
    
    details = {
        'cycles': cycles,
        'duration': duration,
        'cpu_mhz': cpu_mhz,
        'cpu_cores': cpu_cores,
        'theoretical_max_cycles': theoretical_max_cycles,
        'utilization_percent': round(utilization, 2)
    }
    
    return utilization, details

def run_perf_stat(pids, duration=10):
    """
    使用 perf stat 监控进程（CPU和内存）
    
    参数:
        pids: 进程PID列表
        duration: 监控时长（秒），默认10秒
    
    返回:
        (perf_output, cpu_utilization_details)
    """
    # 构建 perf 命令
    pid_args = ",".join(map(str, pids))
    
    # perf stat 命令
    # -p: 指定进程PID
    # -e: 指定事件
    cmd = [ "sudo",
        "perf", "stat",
        "-p", pid_args,
        "-e", "cycles,instructions",
        "sleep", str(duration)
    ]
    
    print(f"Running perf command: {' '.join(cmd)}")
    print(f"Monitoring PIDs: {pid_args}")
    print(f"Duration: {duration} seconds")
    print("-" * 70)
    
    try:
        # 执行 perf 命令
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=duration + 5
        )
        
        perf_output = result.stdout
        
        # 解析cycles并计算CPU利用率
        cycles = parse_perf_cycles(perf_output)
        utilization, details = calculate_cpu_utilization(cycles, duration)
        
        # 添加利用率到输出
        if details:
            perf_output += f"\n\n{'='*70}\n"
            perf_output += "CPU Utilization Analysis:\n"
            perf_output += f"{'='*70}\n"
            perf_output += f"Cycles:              {details['cycles']:,}\n"
            perf_output += f"Duration:            {details['duration']} seconds\n"
            perf_output += f"CPU Frequency:       {details['cpu_mhz']:.2f} MHz\n"
            perf_output += f"CPU Cores:           {details['cpu_cores']}\n"
            perf_output += f"Theoretical Max:     {details['theoretical_max_cycles']:,.0f} cycles\n"
            perf_output += f"CPU Utilization:     {details['utilization_percent']:.2f}%\n"
            perf_output += f"{'='*70}\n"
        
        return perf_output, details
        
    except subprocess.TimeoutExpired:
        print("⚠️  perf command timed out")
        return None, None
    except FileNotFoundError:
        print("❌ perf tool not found. Please install it:")
        print("   sudo apt-get install linux-tools-common linux-tools-generic")
        return None, None
    except PermissionError:
        print("❌ Permission denied. You may need to:")
        print("   1. Run with sudo")
        print("   2. Or adjust perf_event_paranoid:")
        print("      sudo sysctl -w kernel.perf_event_paranoid=-1")
        return None, None

def collect_basic_stats(processes, duration=30, interval=1):
    """
    收集基本的CPU和内存统计，包含时间序列数据
    
    参数:
        processes: psutil.Process对象列表
        duration: 监控时长
        interval: 采样间隔
    
    返回:
        (统计结果字典, 时间序列数据字典)
    """
    print("\nCollecting basic CPU and memory statistics...")
    
    # 初始化CPU监控
    for p in processes:
        try:
            p.cpu_percent()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    
    time.sleep(0.5)
    
    cpu_samples = []
    mem_samples = []
    thread_samples = []
    
    # 时间序列数据 - 按进程组织
    timeseries_data = {}
    for p in processes:
        try:
            timeseries_data[p.pid] = {
                'pid': p.pid,
                'name': p.name(),
                'cpu_percent': [],  # 每秒的CPU使用率
                'memory_mb': [],    # 每秒的内存使用(MB)
                'threads': [],      # 每秒的线程数
                'timestamps': []    # 时间戳
            }
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    
    samples = int(duration / interval)
    start_time = time.time()
    
    for i in range(samples):
        cpu_total = 0.0
        mem_total = 0.0
        threads_total = 0
        current_time = time.time() - start_time
        
        for p in processes:
            try:
                # 使用interval参数，阻塞式测量，与top/mpstat一致
                # 这样每次测量都是基于固定的interval时间窗口
                cpu = p.cpu_percent(interval=interval)
                mem_mb = p.memory_info().rss / 1024 / 1024  # MB
                threads = p.num_threads()
                
                cpu_total += cpu
                mem_total += mem_mb
                threads_total += threads
                
                # 保存时间序列数据
                if p.pid in timeseries_data:
                    timeseries_data[p.pid]['cpu_percent'].append(round(cpu, 2))
                    timeseries_data[p.pid]['memory_mb'].append(round(mem_mb, 2))
                    timeseries_data[p.pid]['threads'].append(threads)
                    timeseries_data[p.pid]['timestamps'].append(round(current_time, 2))
                    
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        cpu_samples.append(cpu_total)
        mem_samples.append(mem_total)
        thread_samples.append(threads_total)
        
        print(f"  [{i+1}/{samples}] CPU: {cpu_total:.2f}%  Memory: {mem_total:.2f} MB  Threads: {threads_total}")
        # 不需要额外sleep，因为cpu_percent(interval)已经阻塞了interval时间
    
    stats = None
    if cpu_samples:
        stats = {
            'cpu_avg': sum(cpu_samples) / len(cpu_samples),
            'cpu_min': min(cpu_samples),
            'cpu_max': max(cpu_samples),
            'mem_avg': sum(mem_samples) / len(mem_samples),
            'mem_min': min(mem_samples),
            'mem_max': max(mem_samples),
            'threads_avg': sum(thread_samples) / len(thread_samples),
            'samples': len(cpu_samples)
        }
    
    return stats, timeseries_data

def save_results_to_json(case_num, stats, timeseries_data, perf_output, test_params, perf_details=None):
    """
    保存测试结果到JSON文件
    
    参数:
        case_num: 测试场景编号
        stats: 统计摘要
        timeseries_data: 时间序列数据
        perf_output: perf输出
        test_params: 测试参数
        perf_details: perf CPU利用率详细信息
    """
    # 创建res目录
    res_dir = "res"
    if not os.path.exists(res_dir):
        os.makedirs(res_dir)
        print(f"Created directory: {res_dir}")
    
    # 生成文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"case{case_num}_perf_{timestamp}.json"
    filepath = os.path.join(res_dir, filename)
    
    # 构建JSON数据
    result = {
        'test_info': {
            'case': case_num,
            'timestamp': timestamp,
            'duration': test_params.get('duration', 'N/A'),
            'rate': test_params.get('rate', 'N/A'),
            'point_num': test_params.get('point_num', 'N/A'),
            'publisher_num': test_params.get('publisher_num', 'N/A'),
            'subscriber_num': test_params.get('subscriber_num', 'N/A')
        },
        'summary': stats if stats else {},
        'processes': {}
    }
    
    # 添加时间序列数据（按进程组织）
    for pid, data in timeseries_data.items():
        result['processes'][str(pid)] = {
            'pid': data['pid'],
            'name': data['name'],
            'timeseries': {
                'timestamps': data['timestamps'],
                'cpu_percent': data['cpu_percent'],
                'memory_mb': data['memory_mb'],
                'threads': data['threads']
            },
            'statistics': {
                'cpu_avg': round(sum(data['cpu_percent']) / len(data['cpu_percent']), 2) if data['cpu_percent'] else 0,
                'cpu_min': round(min(data['cpu_percent']), 2) if data['cpu_percent'] else 0,
                'cpu_max': round(max(data['cpu_percent']), 2) if data['cpu_percent'] else 0,
                'mem_avg': round(sum(data['memory_mb']) / len(data['memory_mb']), 2) if data['memory_mb'] else 0,
                'mem_min': round(min(data['memory_mb']), 2) if data['memory_mb'] else 0,
                'mem_max': round(max(data['memory_mb']), 2) if data['memory_mb'] else 0,
            }
        }
    
    # 添加perf输出（如果有）
    if perf_output:
        result['perf_stats'] = perf_output
    
    # 添加perf CPU利用率详细信息（如果有）
    if perf_details:
        result['perf_cpu_utilization'] = perf_details
    
    # 保存到文件
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Results saved to: {filepath}")
    print(f"   Processes monitored: {len(timeseries_data)}")
    print(f"   Samples per process: {len(list(timeseries_data.values())[0]['timestamps']) if timeseries_data else 0}")
    
    return filepath

def test_case_1(test_params, duration=10, use_perf=False, interval=1.0):
    """
    测试场景1: standalone publisher + standalone subscriber
    
    参数:
        interval: 采样间隔（秒），默认1.0秒
    """
    print("\n" + "=" * 70)
    print("Test Case 1: Standalone Publisher + Standalone Subscriber")
    print("=" * 70)
    
    # 启动节点
    node_processes = launch_standalone_nodes(
        pub_num=test_params["publisher_num"],
        sub_num=test_params["subscriber_num"],
        params=test_params,
        enable_output=False
    )
    
    if not node_processes:
        print("❌ Failed to launch nodes")
        return
    
    print(f"\nLaunched {len(node_processes)} processes:")
    for p in node_processes:
        print(f"  - PID {p.pid}: {p.name()}")
    
    # 获取所有PID（包括子进程）
    all_pids = []
    for p in node_processes:
        all_pids.extend(get_process_tree_pids(p.pid))
    
    print(f"\nTotal processes in tree: {len(all_pids)}")
    print(f"PIDs: {all_pids}")
    
    # 收集基本统计
    stats, timeseries_data = collect_basic_stats(node_processes, duration=duration, interval=interval)
    
    # 使用 perf（如果启用）
    perf_output = None
    perf_details = None
    if use_perf:
        print("\n" + "-" * 70)
        print("Running perf stat analysis...")
        print("-" * 70)
        perf_output, perf_details = run_perf_stat(all_pids, duration=duration)
    
    # 保存结果到JSON
    test_params_copy = test_params.copy()
    test_params_copy['duration'] = duration
    save_results_to_json(1, stats, timeseries_data, perf_output, test_params_copy, perf_details)
    
    # 清理
    print("\nCleaning up...")
    for p in node_processes:
        try:
            p.kill()
        except:
            pass
    
    return stats, perf_output, timeseries_data

def test_case_2_3(test_params, use_dedicated_executors, duration=10, use_perf=False, interval=1.0):
    """
    测试场景2和3: composed nodes
    
    参数:
        use_dedicated_executors: False=多线程执行器, True=专用执行器
        interval: 采样间隔（秒）
    """
    case_num = 3 if use_dedicated_executors else 2
    executor_type = "Dedicated Executors" if use_dedicated_executors else "Multi-threaded Executor"
    
    print("\n" + "=" * 70)
    print(f"Test Case {case_num}: Composed Nodes with {executor_type}")
    print("=" * 70)
    
    # 设置执行器类型
    test_params["use_dedicated_executors"] = use_dedicated_executors
    
    # 启动节点
    node_processes = launch_composed_nodes(params=test_params, enable_output=False)
    
    if not node_processes:
        print("❌ Failed to launch nodes")
        return
    
    print(f"\nLaunched {len(node_processes)} process(es):")
    for p in node_processes:
        print(f"  - PID {p.pid}: {p.name()}")
    
    # 获取所有PID（包括子进程/线程）
    all_pids = []
    for p in node_processes:
        all_pids.extend(get_process_tree_pids(p.pid))
    
    print(f"\nTotal processes in tree: {len(all_pids)}")
    print(f"PIDs: {all_pids}")
    
    # 收集基本统计
    stats, timeseries_data = collect_basic_stats(node_processes, duration=duration, interval=interval)
    
    # 使用 perf（如果启用）
    perf_output = None
    perf_details = None
    if use_perf:
        print("\n" + "-" * 70)
        print("Running perf stat analysis...")
        print("-" * 70)
        perf_output, perf_details = run_perf_stat(all_pids, duration=duration)
    
    # 保存结果到JSON
    test_params_copy = test_params.copy()
    test_params_copy['duration'] = duration
    save_results_to_json(case_num, stats, timeseries_data, perf_output, test_params_copy, perf_details)
    
    # 清理
    print("\nCleaning up...")
    for p in node_processes:
        try:
            p.kill()
        except:
            pass
    
    return stats, perf_output, timeseries_data

def print_summary(case_num, stats, perf_output):
    """打印统计摘要（单行输出）"""
    print("\n" + "=" * 70)
    print(f"Case {case_num} Summary:")
    
    if stats:
        # 单行输出所有关键信息
        print(f"CPU[avg:{stats['cpu_avg']:.2f}% min:{stats['cpu_min']:.2f}% max:{stats['cpu_max']:.2f}%] "
              f"MEM[avg:{stats['mem_avg']:.2f}MB min:{stats['mem_min']:.2f}MB max:{stats['mem_max']:.2f}MB] "
              f"Threads[{stats['threads_avg']:.0f}] "
              f"Samples[{stats['samples']}]")
    
    if perf_output:
        print("\nPerf Stats:")
        print(perf_output)

def main():
    if len(sys.argv) < 2:
        print("Usage: python perf_test.py <test_case> [duration] [use_perf] [interval]")
        print("\nTest cases:")
        print("  1 - Standalone publisher + subscriber")
        print("  2 - Composed nodes with multi-threaded executor")
        print("  3 - Composed nodes with dedicated executors")
        print("\nOptional parameters:")
        print("  duration - Monitoring duration in seconds (default: 10)")
        print("  use_perf - Use perf tool: 'perf' or 'noperf' (default: noperf)")
        print("  interval - Sampling interval in seconds (default: 1.0)")
        print("\nExamples:")
        print("  python perf_test.py 1")
        print("  python perf_test.py 2 30 perf")
        print("  python perf_test.py 3 10 noperf 0.5  # 0.5秒采样间隔")
        sys.exit(1)
    
    # 解析参数
    test_case = int(sys.argv[1])
    duration = int(sys.argv[2]) if len(sys.argv) >= 3 else 10
    use_perf = (len(sys.argv) >= 4 and sys.argv[3] == 'perf')
    interval = float(sys.argv[4]) if len(sys.argv) >= 5 else 1.0
    
    if test_case not in [1, 2, 3]:
        print("❌ Invalid test case. Must be 1, 2, or 3")
        sys.exit(1)
    
    # 测试参数
    test_params = {
        "enable_output_delay": False,
        "enable_output_address": False,
        "publisher_num": 1,
        "subscriber_num": 1,
        "rate": 100,
        "point_num": 10000
    }
    
    print("🚀 ROS2 Performance Test with Perf Analysis")
    print("=" * 70)
    print(f"Test Case: {test_case}, Duration: {duration}s, Interval: {interval}s, Perf: {'Yes' if use_perf else 'No'}")
    print(f"Parameters: rate={test_params['rate']}Hz, point_num={test_params['point_num']}")
    
    # 清理之前的进程
    killall()
    time.sleep(1)
    
    # 执行测试
    stats = None
    perf_output = None
    timeseries_data = None
    
    try:
        if test_case == 1:
            stats, perf_output, timeseries_data = test_case_1(test_params, duration, use_perf, interval)
        elif test_case == 2:
            stats, perf_output, timeseries_data = test_case_2_3(test_params, False, duration, use_perf, interval)
        elif test_case == 3:
            stats, perf_output, timeseries_data = test_case_2_3(test_params, True, duration, use_perf, interval)
        
        # 打印摘要
        print_summary(test_case, stats, perf_output)
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # 确保清理
        print("\nFinal cleanup...")
        killall()
    
    print("\n✅ Test completed")

if __name__ == '__main__':
    main()

