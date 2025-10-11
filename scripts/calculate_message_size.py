#!/usr/bin/python3
"""
计算ROS2消息大小和数据传输量
"""
import sys

def calculate_message_size(point_num):
    """
    计算PolygonStamped消息的大小
    
    消息结构:
        PolygonStamped {
            Header header {
                Time stamp (8 bytes)
                string frame_id (可变长度，这里假设为空或很短)
            }
            Polygon polygon {
                Point32[] points {
                    float32 x (4 bytes)
                    float32 y (4 bytes)
                    float32 z (4 bytes)
                }
            }
        }
    """
    # Header部分
    header_size = 8  # stamp (sec + nanosec)
    header_size += 20  # frame_id估算（字符串开销 + 可能的padding）
    
    # 每个Point32的大小
    point32_size = 4 + 4 + 4  # x, y, z (各4字节float)
    
    # Polygon部分
    polygon_size = point_num * point32_size
    polygon_size += 8  # 数组长度字段
    
    # 总消息大小
    total_size = header_size + polygon_size
    
    # DDS开销（估算）
    dds_overhead = 64  # DDS头部、序列化开销等
    
    # 实际传输大小
    actual_size = total_size + dds_overhead
    
    return {
        'point_num': point_num,
        'point32_size': point32_size,
        'points_total': polygon_size,
        'header_size': header_size,
        'message_size': total_size,
        'dds_overhead': dds_overhead,
        'actual_size': actual_size
    }

def calculate_bandwidth(point_num, rate):
    """
    计算数据传输带宽
    
    参数:
        point_num: 点数
        rate: 发布频率 (Hz)
    """
    msg_info = calculate_message_size(point_num)
    
    # 每秒传输的数据量
    bytes_per_sec = msg_info['actual_size'] * rate
    kb_per_sec = bytes_per_sec / 1024
    mb_per_sec = kb_per_sec / 1024
    
    # 每分钟传输的数据量
    mb_per_min = mb_per_sec * 60
    
    # 每小时传输的数据量
    gb_per_hour = (mb_per_min * 60) / 1024
    
    return {
        'bytes_per_sec': bytes_per_sec,
        'kb_per_sec': kb_per_sec,
        'mb_per_sec': mb_per_sec,
        'mb_per_min': mb_per_min,
        'gb_per_hour': gb_per_hour
    }

def print_message_analysis(point_num, rate=100):
    """打印消息大小分析"""
    msg = calculate_message_size(point_num)
    bw = calculate_bandwidth(point_num, rate)
    
    print("=" * 80)
    print(f"ROS2 消息大小分析 (point_num={point_num}, rate={rate}Hz)")
    print("=" * 80)
    
    print(f"\n📦 消息结构:")
    print(f"  Header:                  {msg['header_size']:>8} bytes")
    print(f"  Point32 × {point_num}:")
    print(f"    每个Point32:           {msg['point32_size']:>8} bytes  (x, y, z各4字节)")
    print(f"    总计:                  {msg['points_total']:>8} bytes")
    print(f"  DDS开销:                 {msg['dds_overhead']:>8} bytes  (序列化、头部等)")
    print(f"  " + "-" * 40)
    print(f"  单条消息总大小:          {msg['actual_size']:>8} bytes  ({msg['actual_size']/1024:.2f} KB)")
    
    print(f"\n📊 数据传输量 (rate={rate}Hz):")
    print(f"  每秒:")
    print(f"    消息数:                {rate:>8} 条")
    print(f"    数据量:                {bw['bytes_per_sec']:>8,.0f} bytes  ({bw['kb_per_sec']:.2f} KB/s = {bw['mb_per_sec']:.2f} MB/s)")
    print(f"  每分钟:")
    print(f"    消息数:                {rate*60:>8,} 条")
    print(f"    数据量:                {bw['mb_per_min']:>8,.2f} MB")
    print(f"  每小时:")
    print(f"    消息数:                {rate*3600:>8,} 条")
    print(f"    数据量:                {bw['gb_per_hour']:>8,.2f} GB")

def compare_point_nums(rate=100):
    """对比不同point_num的影响"""
    test_cases = [10, 100, 1000, 10000, 50000, 100000]
    
    print("=" * 100)
    print(f"不同 point_num 对消息大小和带宽的影响 (rate={rate}Hz)")
    print("=" * 100)
    
    print(f"\n{'point_num':<12} {'消息大小':<15} {'带宽(KB/s)':<15} {'带宽(MB/s)':<15} {'每小时(GB)':<15}")
    print("-" * 100)
    
    for pnum in test_cases:
        msg = calculate_message_size(pnum)
        bw = calculate_bandwidth(pnum, rate)
        
        print(f"{pnum:<12,} {msg['actual_size']:>8,} bytes   "
              f"{bw['kb_per_sec']:>10,.2f} KB/s  "
              f"{bw['mb_per_sec']:>10,.2f} MB/s  "
              f"{bw['gb_per_hour']:>10,.2f} GB/h")
    
    print("=" * 100)
    
    print("\n💡 分析:")
    print("  - point_num从100增加到10000: 消息大小增加约100倍")
    print("  - point_num=10000, rate=100Hz: 约12 MB/s 带宽")
    print("  - point_num=100000: 带宽可达120+ MB/s，对系统压力很大")

def estimate_memory_impact(point_num, rate=100, queue_size=10):
    """
    估算内存影响
    
    参数:
        point_num: 点数
        rate: 频率
        queue_size: 消息队列大小
    """
    msg = calculate_message_size(point_num)
    
    # Publisher端内存
    pub_static = msg['actual_size']  # 静态消息模板
    pub_queue = msg['actual_size'] * queue_size  # 发送队列
    
    # Subscriber端内存
    sub_queue = msg['actual_size'] * queue_size  # 接收队列
    
    # DDS中间件缓存（估算）
    dds_buffer = msg['actual_size'] * 5
    
    total_memory = pub_static + pub_queue + sub_queue + dds_buffer
    
    print("=" * 80)
    print(f"内存使用估算 (point_num={point_num}, queue_size={queue_size})")
    print("=" * 80)
    
    print(f"\n📊 内存占用:")
    print(f"  Publisher:")
    print(f"    静态消息:              {pub_static/1024:>10.2f} KB")
    print(f"    发送队列({queue_size}):        {pub_queue/1024:>10.2f} KB")
    print(f"  Subscriber:")
    print(f"    接收队列({queue_size}):        {sub_queue/1024:>10.2f} KB")
    print(f"  DDS缓存:                 {dds_buffer/1024:>10.2f} KB")
    print(f"  " + "-" * 50)
    print(f"  估算总计:                {total_memory/1024:>10.2f} KB ({total_memory/1024/1024:.2f} MB)")
    
    print(f"\n💡 说明:")
    print(f"  - 这只是消息数据的内存占用")
    print(f"  - 实际内存还包括: ROS2运行时、DDS库、线程栈等")
    print(f"  - 典型ROS2节点基础开销: 20-30 MB")

def main():
    if len(sys.argv) < 2:
        print("用法: python calculate_message_size.py <point_num> [rate]")
        print("\n功能: 计算ROS2消息大小和数据传输量")
        print("\n参数:")
        print("  point_num - 消息中的点数")
        print("  rate      - 发布频率(Hz), 默认100")
        print("\n示例:")
        print("  python calculate_message_size.py 100")
        print("  python calculate_message_size.py 10000 100")
        print("  python calculate_message_size.py compare  # 对比不同point_num")
        sys.exit(1)
    
    if sys.argv[1] == "compare":
        rate = int(sys.argv[2]) if len(sys.argv) >= 3 else 100
        compare_point_nums(rate)
    else:
        point_num = int(sys.argv[1])
        rate = int(sys.argv[2]) if len(sys.argv) >= 3 else 100
        
        print_message_analysis(point_num, rate)
        print()
        estimate_memory_impact(point_num, rate)

if __name__ == '__main__':
    main()

