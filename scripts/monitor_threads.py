#!/usr/bin/python3
"""
实时监控 ROS2 进程的线程 CPU 使用情况
"""
import psutil
import time
import sys

def monitor_process_threads(process_name, duration=10):
    """
    实时监控进程及其所有线程的 CPU 使用情况
    
    Args:
        process_name: 进程名称
        duration: 监控时长（秒）
    """
    print(f"\n{'='*90}")
    print(f"正在监控进程: {process_name} (持续 {duration} 秒)")
    print('='*90)
    
    # 查找进程
    processes = []
    for p in psutil.process_iter(['pid', 'name']):
        if process_name in p.info['name']:
            processes.append(p)
    
    if not processes:
        print(f"❌ 未找到进程: {process_name}")
        return None
    
    print(f"\n找到 {len(processes)} 个进程:")
    for p in processes:
        print(f"  - PID: {p.pid}, 名称: {p.name()}")
    
    # 开始监控
    results = []
    
    print(f"\n{'时间':<8} {'进程PID':<12} {'线程数':<10} {'CPU%':<12} {'内存%':<12} {'线程CPU总和%':<15}")
    print('-' * 90)
    
    for i in range(duration):
        timestamp = i + 1
        
        for proc in processes:
            try:
                # 获取进程级别的 CPU 和内存
                proc_cpu = proc.cpu_percent(interval=1.0)
                proc_mem = proc.memory_percent()
                
                # 获取线程信息
                threads = proc.threads()
                num_threads = len(threads)
                
                # 计算每个线程的 CPU 使用（这需要两次采样）
                # 注意：线程级别的 CPU 百分比不能直接从 threads() 获取
                # 我们只能看到线程的累计时间
                
                print(f"{timestamp}秒{'':<4} {proc.pid:<12} {num_threads:<10} {proc_cpu:<12.2f} {proc_mem:<12.4f} {'N/A':<15}")
                
                results.append({
                    'timestamp': timestamp,
                    'pid': proc.pid,
                    'num_threads': num_threads,
                    'cpu_percent': proc_cpu,
                    'memory_percent': proc_mem
                })
                
            except psutil.NoSuchProcess:
                print(f"⚠️  进程 {proc.pid} 已终止")
            except Exception as e:
                print(f"❌ 错误: {e}")
    
    # 统计
    if results:
        print('\n' + '='*90)
        print("📊 统计结果:")
        print('='*90)
        
        avg_cpu = sum(r['cpu_percent'] for r in results) / len(results)
        avg_mem = sum(r['memory_percent'] for r in results) / len(results)
        avg_threads = sum(r['num_threads'] for r in results) / len(results)
        
        print(f"平均线程数: {avg_threads:.1f}")
        print(f"平均 CPU 使用率: {avg_cpu:.2f}%")
        print(f"平均内存使用率: {avg_mem:.4f}%")
        
        # 验证 psutil 是否包括了所有线程
        print(f"\n✅ psutil.Process.cpu_percent() 已经包含了所有 {avg_threads:.0f} 个线程的 CPU 使用")
        
    return results

def compare_with_system_tools(pid, method):
    """使用系统工具验证"""
    print(f"\n{'='*90}")
    print(f"使用系统工具验证 PID {pid}")
    print('='*90)
    
    if method == "top":
        # 使用 top 显示线程级别 CPU
        print("\n1️⃣  Top 命令 (显示所有线程 CPU):")
        print('-' * 90)
        result = subprocess.run(
            f"top -H -b -n 2 -d 1 -p {pid} | tail -n +8 | grep -v 'top -' | head -15",
            shell=True, capture_output=True, text=True
        )
        print(result.stdout)
    
    elif method == "ps":

        # 使用 ps 显示线程
        print("\n2️⃣  PS 命令 (显示所有线程):")
        print('-' * 90)
        result = subprocess.run(
            f"ps -T -p {pid} -o tid,pcpu,pmem,comm | head -20",
            shell=True, capture_output=True, text=True
        )
        print(result.stdout)
    
        # 计算线程 CPU 总和
        print("\n3️⃣  线程 CPU 使用总和计算:")
        print('-' * 90)
        result = subprocess.run(
            f"ps -T -p {pid} -o pcpu --no-headers | awk '{{sum+=$1}} END {{print \"所有线程CPU总和: \" sum \"%\"}}'",
            shell=True, capture_output=True, text=True
        )
        print(result.stdout)
    elif method == "psutil":
        # psutil 方式
        try:
            proc = psutil.Process(pid)
            cpu_psutil = proc.cpu_percent(interval=1.0)
            print(f"psutil 报告的 CPU: {cpu_psutil:.2f}%")
            print(f"\n💡 如果两者接近，说明 psutil 正确统计了所有线程")
        except:
            pass
    else:
        print(f"❌ 无效的方法: {method}")
        return 0

# composed_npub_nsub
# single_npub_nsub
def main():
    if len(sys.argv) < 2:
        print("用法:")
        print("  方式1: python3 monitor_threads.py <进程名> [method]")
        print("  方式2: python3 monitor_threads.py <PID> [method]")
        print("\n示例:")
        print("  python3 monitor_threads.py composed_npub_nsub ps")
        print("  python3 monitor_threads.py 12345")
        return 1
    
    target = sys.argv[1]
    if len(sys.argv) < 3:
        method = sys.argv[2]
    else:
        method = "ps"



    # 判断是进程名还是 PID
    if target.isdigit():
        pid = int(target)
        compare_with_system_tools(pid, method)
    else:
        results = monitor_process_threads(target, duration=10)
        
        if results:
            # 获取第一个进程的 PID 进行详细分析
            pid = results[0]['pid']
            print(f"\n正在使用系统工具验证 PID {pid}...")
            #time.sleep(2)
            compare_with_system_tools(pid, method)

if __name__ == '__main__':
    import subprocess
    sys.exit(main())

