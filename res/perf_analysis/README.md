# Perf 性能分析工具使用指南

## 快速开始

### 1. 基本的 perf 命令

#### 记录性能数据 (15秒)
```bash
sudo perf record -F 99 -g --call-graph dwarf -p <PID> -o output.perf.data sleep 15
```

参数说明:
- `-F 99`: 采样频率 99Hz (每秒采样 99 次)
- `-g`: 记录调用栈
- `--call-graph dwarf`: 使用 DWARF 调试信息获取更准确的调用栈
- `-p <PID>`: 指定要监控的进程 ID
- `-o output.perf.data`: 输出文件名
- `sleep 15`: 记录 15 秒

#### 生成报告
```bash
# 交互式查看 (推荐)
sudo perf report -i output.perf.data

# 保存到文件
sudo perf report -i output.perf.data --stdio > output.report

# 只看 self% (不包括子函数)
sudo perf report -i output.perf.data --stdio --no-children > output.report
```

#### 实时监控
```bash
sudo perf top -p <PID> -g
```

### 2. 使用我们的脚本

#### 自动化分析脚本
```bash
# 分析单个 case
python3 scripts/perf_profile.py --cases 2 --duration 15

# 对比多个 cases
python3 scripts/perf_profile.py --cases 2 3 4 --duration 20

# 分析指定 PID
python3 scripts/perf_profile.py --pid 12345 --duration 10

# 实时查看
python3 scripts/perf_profile.py --pid 12345 --top --duration 10
```

#### 对比分析
```bash
python3 scripts/analyze_perf_diff.py \
    res/perf_analysis/case2_manual.perf.report \
    res/perf_analysis/case3_manual.perf.report
```

### 3. 手动分析流程

#### Step 1: 启动要分析的进程
```bash
# Case 2: MultiThreadedExecutor
ros2 launch ros2_topic_performance composed_npub_nsub.launch.py \
    pub_num:=10 sub_num:=1 point_num:=100 rate:=100 \
    enable_output_delay:=False enable_output_address:=False &

# 等待启动
sleep 3

# 获取 PID
pgrep -af composed_npub_nsub | grep -v python | grep -v ros2
```

#### Step 2: 记录性能数据
```bash
# 假设 PID 是 12345
sudo perf record -F 99 -g --call-graph dwarf -p 12345 \
    -o res/perf_analysis/case2.perf.data sleep 15
```

#### Step 3: 生成报告
```bash
# 完整报告
sudo perf report -i res/perf_analysis/case2.perf.data --stdio \
    > res/perf_analysis/case2.perf.report

# 只看热点函数 (前 50 行)
sudo perf report -i res/perf_analysis/case2.perf.data --stdio --no-children \
    | head -50

# 提取 self% 热点
sudo perf report -i res/perf_analysis/case2.perf.data --stdio --no-children \
    | grep -E "^\s+[0-9]+\.[0-9]+%" | head -30
```

#### Step 4: 清理
```bash
pkill -f composed_npub_nsub
```

### 4. 理解 perf 输出

#### Children% vs Self%

- **Children%**: 函数自身 + 它调用的所有子函数的 CPU 时间
- **Self%**: 函数自身的 CPU 时间 (不包括子函数)

示例:
```
Children%    Self%    Function
46.61%       0.00%    __clone3         ← 线程创建，所有时间都在子函数中
11.98%      11.98%    collect_entities ← 函数自身就花了 11.98% CPU
```

#### 如何找到真正的热点?

1. **看 Self% 列** - 这是函数自身的开销
2. **关注 Self% > 5% 的函数** - 这些是真正的热点
3. **查看调用栈** - 理解函数被谁调用

#### 常见热点函数的含义

| 函数 | 含义 | 优化方向 |
|------|------|----------|
| `collect_entities()` | 收集回调实体 | 减少回调数量，使用 Dedicated Executors |
| `vector::erase()` | 删除向量元素 | 避免频繁删除，使用固定大小容器 |
| `operator new()` | 动态内存分配 | 使用对象池，预分配内存 |
| `~__shared_count()` | 智能指针析构 | 减少智能指针拷贝，使用引用 |
| `mutex::lock()` | 互斥锁 | 减少锁粒度，使用无锁数据结构 |
| `rmw_wait()` | RMW 等待 | 调整 QoS，减少等待时间 |

### 5. 高级用法

#### 生成火焰图
```bash
# 1. 记录数据
sudo perf record -F 99 -g -p <PID> sleep 30

# 2. 生成脚本
sudo perf script > out.perf

# 3. 下载 FlameGraph 工具
git clone https://github.com/brendangregg/FlameGraph.git

# 4. 生成火焰图
./FlameGraph/stackcollapse-perf.pl out.perf > out.folded
./FlameGraph/flamegraph.pl out.folded > flamegraph.svg

# 5. 在浏览器中打开
firefox flamegraph.svg
```

#### 只分析特定函数
```bash
# 只看 rclcpp 相关的函数
sudo perf report -i output.perf.data --stdio | grep rclcpp

# 只看内存分配
sudo perf report -i output.perf.data --stdio | grep -E "new|malloc|free"

# 只看 FastDDS
sudo perf report -i output.perf.data --stdio | grep -E "eprosima|fastdds"
```

#### 对比两次运行
```bash
# 第一次运行
sudo perf record -F 99 -g -p <PID1> -o run1.perf.data sleep 15

# 第二次运行
sudo perf record -F 99 -g -p <PID2> -o run2.perf.data sleep 15

# 对比
sudo perf diff run1.perf.data run2.perf.data
```

### 6. 常见问题

#### Q: perf 提示权限不足?
```bash
# 临时解决
sudo sysctl -w kernel.perf_event_paranoid=1

# 永久解决
echo "kernel.perf_event_paranoid=1" | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

#### Q: 调用栈不完整?
```bash
# 使用 DWARF 格式
sudo perf record -F 99 -g --call-graph dwarf -p <PID> sleep 15

# 或者使用 fp (frame pointer)
sudo perf record -F 99 -g --call-graph fp -p <PID> sleep 15
```

#### Q: 采样频率应该设置多少?
- **99Hz (默认)**: 适合大多数情况
- **999Hz**: 需要更精确的分析
- **49Hz**: 减少开销，适合长时间监控

#### Q: 如何减少 perf 的开销?
```bash
# 降低采样频率
sudo perf record -F 49 -p <PID> sleep 30

# 不记录调用栈
sudo perf record -F 99 -p <PID> sleep 30

# 只记录特定事件
sudo perf record -e cycles -p <PID> sleep 30
```

### 7. 分析 Case 2 vs Case 3 的示例

完整的分析流程:

```bash
# 1. 启动 Case 2
ros2 launch ros2_topic_performance composed_npub_nsub.launch.py \
    pub_num:=10 sub_num:=1 point_num:=100 rate:=100 \
    enable_output_delay:=False enable_output_address:=False &
sleep 3
PID2=$(pgrep -f composed_npub_nsub | grep -v python | grep -v ros2 | head -1)
echo "Case 2 PID: $PID2"

# 2. 记录 Case 2
sudo perf record -F 99 -g --call-graph dwarf -p $PID2 \
    -o res/perf_analysis/case2.perf.data sleep 15

# 3. 生成 Case 2 报告
sudo perf report -i res/perf_analysis/case2.perf.data --stdio --no-children \
    | head -50 > res/perf_analysis/case2.report

# 4. 清理
pkill -f composed_npub_nsub
sleep 2

# 5. 启动 Case 3
ros2 launch ros2_topic_performance composed_npub_nsub.launch.py \
    pub_num:=10 sub_num:=1 point_num:=100 rate:=100 \
    use_dedicated_executors:=True \
    enable_output_delay:=False enable_output_address:=False &
sleep 3
PID3=$(pgrep -f composed_npub_nsub | grep -v python | grep -v ros2 | head -1)
echo "Case 3 PID: $PID3"

# 6. 记录 Case 3
sudo perf record -F 99 -g --call-graph dwarf -p $PID3 \
    -o res/perf_analysis/case3.perf.data sleep 15

# 7. 生成 Case 3 报告
sudo perf report -i res/perf_analysis/case3.perf.data --stdio --no-children \
    | head -50 > res/perf_analysis/case3.report

# 8. 清理
pkill -f composed_npub_nsub

# 9. 对比分析
echo "=== Case 2 Top Hotspots ==="
cat res/perf_analysis/case2.report | grep -E "^\s+[0-9]+\.[0-9]+%" | head -10

echo ""
echo "=== Case 3 Top Hotspots ==="
cat res/perf_analysis/case3.report | grep -E "^\s+[0-9]+\.[0-9]+%" | head -10
```

### 8. 参考资料

- [Perf Wiki](https://perf.wiki.kernel.org/)
- [Brendan Gregg's Perf Examples](http://www.brendangregg.com/perf.html)
- [FlameGraph](https://github.com/brendangregg/FlameGraph)
- [ROS2 Performance Best Practices](https://docs.ros.org/en/humble/Tutorials/Performance/Performance-Best-Practices.html)

## 总结

通过 perf 分析，我们发现:

1. **Case 2 (MultiThreadedExecutor)** 的主要开销:
   - 11.98% 在 `collect_entities()`
   - 10.91% 在 `vector::erase()`
   - 总计 ~28% 在内存管理上

2. **Case 3 (Dedicated Executors)** 的优势:
   - 更少的内存管理开销
   - 更简单的向量操作
   - 无需频繁的 collect 和 erase

3. **性能差异**: Case 2 的 CPU 利用率是 Case 3 的 **2.3倍**

详细分析请参考: [ANALYSIS_SUMMARY.md](./ANALYSIS_SUMMARY.md)

