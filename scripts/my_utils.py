#!/usr/bin/python3
import subprocess
import time
import psutil
import os

def monitor_with_ps(pids, duration, interval=1.0):
    """
    使用ps命令监控进程
    
    参数:
        pids: PID列表
        duration: 监控时长（秒）
        interval: 采样间隔（秒）
    
    返回:
        (avg_cpu, avg_mem_mb, timeseries_data)
    """
    samples = int(duration / interval)
    cpu_sum = 0.0
    mem_sum = 0.0
    valid_samples = 0
    timeseries_data = {}
    
    pid_str = ",".join(map(str, pids))
    
    for i in range(samples):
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
                    mem_percent = float(parts[2])
                    rss_mb = int(parts[3]) / 1024
                    program = parts[4]
                    
                    sample_cpu += cpu
                    sample_mem += rss_mb
                    
                    # 保存时间序列
                    if pid not in timeseries_data:
                        timeseries_data[pid] = {
                            'pid': pid,
                            'name': program,
                            'cpu_percent': [],
                            'memory_mb': [],
                            'timestamps': []
                        }
                    
                    timeseries_data[pid]['cpu_percent'].append(round(cpu, 2))
                    timeseries_data[pid]['memory_mb'].append(round(rss_mb, 2))
                    timeseries_data[pid]['timestamps'].append(round(i * interval, 2))
            
            cpu_sum += sample_cpu
            mem_sum += sample_mem
            valid_samples += 1
        else:
            break
        
        time.sleep(interval)
    
    avg_cpu = cpu_sum / valid_samples if valid_samples > 0 else 0
    avg_mem = mem_sum / valid_samples if valid_samples > 0 else 0
    
    return avg_cpu, avg_mem, timeseries_data

def monitor_with_psutil(processes, duration, interval=1.0):
    """
    使用psutil监控进程，并收集时间序列数据
    
    参数:
        processes: psutil.Process对象列表
        duration: 监控时长（秒）
        interval: 采样间隔（秒）
    
    返回:
        (avg_cpu, avg_mem_mb, timeseries_data)
    """
    # 初始化CPU监控
    for p in processes:
        try:
            p.cpu_percent()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    
    time.sleep(0.5)
    
    samples = int(duration / interval)
    cpu_sum = 0.0
    mem_sum = 0.0
    valid_samples = 0
    timeseries_data = {}
    
    for i in range(samples):
        sample_cpu = 0.0
        sample_mem = 0.0
        
        for p in processes:
            try:
                cpu = p.cpu_percent(interval=interval)
                mem_mb = p.memory_info().rss / 1024 / 1024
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
                
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                break
        
        cpu_sum += sample_cpu
        mem_sum += sample_mem
        valid_samples += 1
    
    avg_cpu = cpu_sum / valid_samples if valid_samples > 0 else 0
    avg_mem = mem_sum / valid_samples if valid_samples > 0 else 0
    
    return avg_cpu, avg_mem, timeseries_data

def get_process(name):
    processes = []
    for p in psutil.process_iter(['name']):
        if p.info['name'] == name:
            processes.append(p)
    return processes

def run_launch_cmd(launch_file, params={}, enable_output=False):
    """
    运行ROS2 launch命令
    
    参数:
        launch_file: launch文件名
        params: 参数字典
        enable_output: 是否显示节点输出（默认False，不显示）
    """
    # 设置ROS2环境
    env = os.environ.copy()
    env['ROS_DOMAIN_ID'] = '0'
    
    cmd = "ros2 launch ros2_topic_performance " + launch_file
    for k,v in params.items():
        cmd += " "+k+":="+str(v)
    
    if enable_output:
        # 显示输出到终端
        subprocess.Popen([cmd], shell=True, env=env)
    else:
        # 隐藏输出（默认行为，用于性能测试）
        subprocess.Popen([cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, shell=True, env=env)

def killall():
    node_processes = get_process("standalone_publisher") + \
                     get_process("standalone_subscriber") + \
                     get_process("composed_npub_nsub")
    for p in node_processes:
        p.kill()

def launch_standalone_nodes(pub_num, sub_num, params, enable_output=False):
    """
    启动独立的publisher和subscriber节点
    
    参数:
        enable_output: 是否显示节点的printf/日志输出
    """
    for i in range(pub_num):
        params["name"] = "publisher" + str(i)
        run_launch_cmd(launch_file="standalone_publisher.launch.py", params=params, enable_output=enable_output)
    for i in range(sub_num):
        params["name"] = "subscriber" + str(i)
        run_launch_cmd(launch_file="standalone_subscriber.launch.py", params=params, enable_output=enable_output)
    time.sleep(1)
    node_processes = get_process("standalone_publisher") + get_process("standalone_subscriber")
    return node_processes

def launch_composed_nodes(params, enable_output=False):
    """
    启动组合节点
    
    参数:
        enable_output: 是否显示节点的printf/日志输出
    """
    run_launch_cmd(launch_file="composed_npub_nsub.launch.py", params=params, enable_output=enable_output)
    time.sleep(1)
    node_processes = get_process("composed_npub_nsub")
    return node_processes

def performace_test(node_processes, time_sec = 5, enable_ouput = False, mem_unit='percent'):
    """
    监控进程性能
    
    参数:
        node_processes: 进程列表
        time_sec: 监控时长（秒）
        enable_ouput: 是否输出详细信息
        mem_unit: 内存单位 'percent'(百分比), 'MB'(兆字节), 'KB'(千字节)
    
    返回:
        cpu_percent: 平均CPU使用率（%）
        memory_value: 平均内存使用（单位由mem_unit决定）
    """
    # 等待进程稳定并获取初始CPU使用率
    time.sleep(1)
    
    # 初始化CPU使用率计算
    for p in node_processes:
        p.cpu_percent()  # 第一次调用返回0，用于初始化
    
    cpu_sum = 0
    mem_sum = 0
    cnt = 0
    
    while(cnt<time_sec):
        cpu_percent = 0.0
        for p in node_processes:
            try:
                cpu_percent = cpu_percent + p.cpu_percent()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                print(f"Warning: Cannot access process {p.pid}")
                continue
        
        # 根据指定单位获取内存使用量
        memory_value = 0.0
        for p in node_processes:
            try:
                if mem_unit == 'MB':
                    # 获取RSS(常驻内存集)，单位MB
                    memory_value += p.memory_info().rss / 1024 / 1024
                elif mem_unit == 'KB':
                    # 获取RSS，单位KB
                    memory_value += p.memory_info().rss / 1024
                else:  # 默认使用百分比
                    memory_value += p.memory_percent()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                print(f"Warning: Cannot access process {p.pid}")
                continue
                
        if enable_ouput:
            unit_str = '%' if mem_unit == 'percent' else mem_unit
            print(f"cpu: {cpu_percent:.2f}%  memory: {memory_value:.2f} {unit_str}")
            print("------------------------------------------------")
        
        time.sleep(1.0)
        mem_sum += memory_value
        cpu_sum += cpu_percent
        cnt=cnt+1
    
    return cpu_sum/cnt, mem_sum/cnt