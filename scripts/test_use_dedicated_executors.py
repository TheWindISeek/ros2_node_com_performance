#!/usr/bin/python3
"""
ROS2 性能测试脚本 - 支持多种测试场景
"""
import time
import argparse
import json
import os
from datetime import datetime
from my_utils import *

# test standalone nodes
def test_standalone_nodes(params, debug=False, mem_unit='MB', show_node_output=False, duration=10, method='psutil', interval=1.0):
    """测试场景1: Standalone节点"""
    node_processes = launch_standalone_nodes(
        pub_num=params["publisher_num"],
        sub_num=params["subscriber_num"],
        params=params,
        enable_output=show_node_output
    )
    
    # 根据方法选择监控方式
    timeseries_data = None
    if method == 'ps':
        pids = [p.pid for p in node_processes]
        cpu_percent, memory_value, timeseries_data = monitor_with_ps(pids, duration, interval)
    else:
        # psutil方法也返回时间序列数据
        cpu_percent, memory_value, timeseries_data = monitor_with_psutil(node_processes, duration, interval)
    
    unit_str = '%' if mem_unit == 'percent' else mem_unit
    print(f"Result: avg_cpu={cpu_percent:.2f}% avg_mem={memory_value:.2f}{unit_str}")
    
    for p in node_processes:
        p.kill()
    
    return cpu_percent, memory_value, timeseries_data

# test composition nodes
def test_composed_nodes(params, debug=False, mem_unit='MB', show_node_output=False, duration=10, method='psutil', interval=1.0):
    """测试场景2/3: Composed节点"""
    node_processes = launch_composed_nodes(params=params, enable_output=show_node_output)
    
    # 根据方法选择监控方式
    timeseries_data = None
    if method == 'ps':
        pids = [p.pid for p in node_processes]
        cpu_percent, memory_value, timeseries_data = monitor_with_ps(pids, duration, interval)
    else:
        # psutil方法也返回时间序列数据
        cpu_percent, memory_value, timeseries_data = monitor_with_psutil(node_processes, duration, interval)
    
    unit_str = '%' if mem_unit == 'percent' else mem_unit
    print(f"Result: avg_cpu={cpu_percent:.2f}% avg_mem={memory_value:.2f}{unit_str}")
    
    for p in node_processes:
        p.kill()
    
    return cpu_percent, memory_value, timeseries_data

def main(): 
    # 创建参数解析器
    parser = argparse.ArgumentParser(
        description='ROS2 Topic Performance Test',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 测试所有场景，point_num=1000
  python %(prog)s --case 0 --point-num 1000
  
  # 只测试场景2，rate=200Hz
  python %(prog)s --case 2 --rate 200 --point-num 10000
  
  # 测试场景1，2个pub + 3个sub
  python %(prog)s --case 1 --pub-num 2 --sub-num 3
  
  # 显示详细输出
  python %(prog)s --case 3 --verbose --debug
        """
    )
    
    # 测试场景选择
    parser.add_argument('--case', '-c', type=int, default=0, choices=[0, 1, 2, 3],
                        help='测试场景: 0=全部, 1=standalone, 2=composed(multi-thread), 3=composed(dedicated) (默认: 0)')
    
    # ROS2参数
    parser.add_argument('--rate', '-r', type=int, default=100,
                        help='消息发布频率(Hz) (默认: 100)')
    parser.add_argument('--point-num', '-p', type=int, default=100,
                        help='每条消息的点数 (默认: 100)')
    parser.add_argument('--pub-num', type=int, default=1,
                        help='Publisher数量 (默认: 1)')
    parser.add_argument('--sub-num', type=int, default=1,
                        help='Subscriber数量 (默认: 1)')
    
    # 测试参数
    parser.add_argument('--duration', '-d', type=int, default=10,
                        help='每个测试的监控时长(秒) (默认: 10)')
    parser.add_argument('--mem-unit', type=str, default='MB', choices=['MB', 'KB', 'percent'],
                        help='内存单位 (默认: MB)')
    
    # 监控方式
    parser.add_argument('--method', '-m', type=str, default='psutil', choices=['ps', 'psutil'],
                        help='监控方式: ps=使用ps命令, psutil=使用psutil库 (默认: psutil)')
    
    # 输出控制
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='显示节点的printf/日志输出')
    parser.add_argument('--debug', action='store_true',
                        help='显示每秒的性能数据')
    parser.add_argument('--quiet', '-q', action='store_true',
                        help='安静模式，只输出最终结果')
    parser.add_argument('--no-save', action='store_true',
                        help='不保存结果到JSON文件（默认保存）')
    
    args = parser.parse_args()
    
    # 构建测试参数
    test_params = {
        "enable_output_delay": False,
        "enable_output_address": False,
        "publisher_num": args.pub_num,
        "subscriber_num": args.sub_num,
        "rate": args.rate,
        "point_num": args.point_num
    }
    
    # 打印配置信息
    if not args.quiet:
        print("=" * 70)
        print("ROS2 Topic Performance Test")
        print("=" * 70)
        print(f"Test case:    {args.case} (0=all, 1=standalone, 2=composed-multi, 3=composed-dedicated)")
        print(f"Method:       {args.method} (ps=轻量, psutil=详细)")
        print(f"Rate:         {args.rate} Hz")
        print(f"Point num:    {args.point_num}")
        print(f"Pub/Sub num:  {args.pub_num}/{args.sub_num}")
        print(f"Duration:     {args.duration}s")
        print(f"Memory unit:  {args.mem_unit}")
        print(f"Save JSON:    {not args.no_save}")
        print("=" * 70)
    
    # 清理之前的进程
    killall()
    time.sleep(0.5)
    
    # 运行测试
    results = {}
    all_timeseries = {}
    
    # Case 1: Standalone
    if args.case == 0 or args.case == 1:
        if not args.quiet:
            print("\n[Case 1] Standalone publisher and subscriber")
        cpu, mem, ts_data = test_standalone_nodes(
            test_params, 
            debug=args.debug, 
            mem_unit=args.mem_unit, 
            show_node_output=args.verbose,
            duration=args.duration,
            method=args.method,
            interval=1.0
        )
        results['case1'] = {'cpu': cpu, 'mem': mem}
        if ts_data:
            all_timeseries['case1'] = ts_data
        time.sleep(1)
    
    # Case 2: Composed with multi-threaded executor
    if args.case == 0 or args.case == 2:
        if not args.quiet:
            print("\n[Case 2] Composed with multi-threaded executor")
        test_params["use_dedicated_executors"] = False
        cpu, mem, ts_data = test_composed_nodes(
            test_params, 
            debug=args.debug, 
            mem_unit=args.mem_unit, 
            show_node_output=args.verbose,
            duration=args.duration,
            method=args.method,
            interval=1.0
        )
        results['case2'] = {'cpu': cpu, 'mem': mem}
        if ts_data:
            all_timeseries['case2'] = ts_data
        time.sleep(1)
    
    # Case 3: Composed with dedicated executors
    if args.case == 0 or args.case == 3:
        if not args.quiet:
            print("\n[Case 3] Composed with dedicated executors")
        test_params["use_dedicated_executors"] = True
        cpu, mem, ts_data = test_composed_nodes(
            test_params, 
            debug=args.debug, 
            mem_unit=args.mem_unit, 
            show_node_output=args.verbose,
            duration=args.duration,
            method=args.method,
            interval=1.0
        )
        results['case3'] = {'cpu': cpu, 'mem': mem}
        if ts_data:
            all_timeseries['case3'] = ts_data
    
    # 打印总结
    if not args.quiet and len(results) > 1:
        print("\n" + "=" * 70)
        print("Summary")
        print("=" * 70)
        unit_str = '%' if args.mem_unit == 'percent' else args.mem_unit
        for case, data in results.items():
            print(f"{case}: CPU={data['cpu']:.2f}% MEM={data['mem']:.2f}{unit_str}")
    
    # 保存JSON（默认保存，除非指定--no-save）
    if not args.no_save and all_timeseries:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        res_dir = "res"
        if not os.path.exists(res_dir):
            os.makedirs(res_dir)
        
        # 构建详细文件名
        # 格式: test_case{X}_pub{N}_sub{M}_point{P}_rate{R}_{method}_{timestamp}.json
        if args.case == 0:
            case_str = "all"
        else:
            case_str = f"{args.case}"
        
        filename = f"test_case{case_str}_pub{args.pub_num}_sub{args.sub_num}_point{args.point_num}_rate{args.rate}_{args.method}_{timestamp}.json"
        filepath = os.path.join(res_dir, filename)
        
        output_data = {
            'test_info': {
                'case': args.case,
                'method': args.method,
                'timestamp': timestamp,
                'rate': args.rate,
                'point_num': args.point_num,
                'pub_num': args.pub_num,
                'sub_num': args.sub_num,
                'duration': args.duration,
                'mem_unit': args.mem_unit
            },
            'results': results,
            'timeseries': all_timeseries
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n✅ Results saved to: {filepath}")

if __name__ == '__main__':
    main()