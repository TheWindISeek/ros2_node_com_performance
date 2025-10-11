#!/usr/bin/python3
"""
快速对比所有三种测试场景
"""
import subprocess
import sys
import time

def run_test_case(case_num, duration=30):
    """运行单个测试场景"""
    print(f"\n{'='*70}")
    print(f"开始测试场景 {case_num}")
    print('='*70)
    
    cmd = ["python", "scripts/perf_test.py", str(case_num), str(duration), 'perf']
    result = subprocess.run(cmd)
    
    if result.returncode != 0:
        print(f"⚠️  场景 {case_num} 测试失败")
        return False
    
    time.sleep(2)  # 等待清理完成
    return True

def main():
    duration = int(sys.argv[1]) if len(sys.argv) >= 2 else 30
    
    print("🚀 ROS2 性能对比测试")
    print("="*70)
    print(f"监控时长: {duration} 秒/场景")
    print(f"测试场景: 3个")
    print(f"预计总时长: ~{duration * 3 + 10} 秒")
    print("="*70)
    
    results = {}
    
    # 测试场景1
    if run_test_case(1, duration):
        results[1] = "✅ 成功"
    else:
        results[1] = "❌ 失败"
    
    # 测试场景2
    if run_test_case(2, duration):
        results[2] = "✅ 成功"
    else:
        results[2] = "❌ 失败"
    
    # 测试场景3
    if run_test_case(3, duration):
        results[3] = "✅ 成功"
    else:
        results[3] = "❌ 失败"
    
    # 打印总结
    print("\n" + "="*70)
    print("测试总结")
    print("="*70)
    print(f"场景1 (Standalone):            {results[1]}")
    print(f"场景2 (Composed Multi-thread):  {results[2]}")
    print(f"场景3 (Composed Dedicated):     {results[3]}")
    print("="*70)
    
    print("\n💡 提示: 查看上方输出了解详细性能数据")
    print("   或运行单独的测试: python scripts/perf_test.py <1|2|3> [duration]")

if __name__ == '__main__':
    main()

