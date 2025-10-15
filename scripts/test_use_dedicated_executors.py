#!/usr/bin/python3
import time
from my_utils import * 

def print_pid(node_processes):
    print("pid: ", end=" ")
    for p in node_processes:
        print(p.pid, end=" ")
    print()

# test standalone nodes
def test_standalone_nodes(params = {},debug = False, run_time = 10):
    # launch
    node_processes = launch_standalone_nodes(pub_num=params["publisher_num"],sub_num=params["subscriber_num"],params=params)
    print_pid(node_processes)
    cpu_percent, memory_percent, user_time, system_time, total_time, num_threads = performace_test(node_processes,time_sec=run_time,enable_ouput=debug)
    print(f"cpu: {cpu_percent:.2f}  memory: {memory_percent:.4f}")
    print(f"threads: {num_threads}  user_time: {user_time:.3f}s  system_time: {system_time:.3f}s  total_time: {total_time:.3f}s")
    print(f"user%: {user_time/run_time*100:.1f}%  system%: {system_time/run_time*100:.1f}%")
    for p in node_processes:
        p.kill()

# test composition nodes
def test_composed_nodes(params = {},debug = False, run_time = 10):
    # launch
    node_processes = launch_composed_nodes(params=params)
    print_pid(node_processes)
    cpu_percent, memory_percent, user_time, system_time, total_time, num_threads = performace_test(node_processes,time_sec=run_time,enable_ouput=debug)
    print(f"cpu: {cpu_percent:.2f}  memory: {memory_percent:.4f}")
    print(f"threads: {num_threads}  user_time: {user_time:.3f}s  system_time: {system_time:.3f}s  total_time: {total_time:.3f}s")
    print(f"user%: {user_time/run_time*100:.1f}%  system%: {system_time/run_time*100:.1f}%")
    for p in node_processes:
        p.kill()

# test single nodes
def test_single_nodes(params = {},debug = False, run_time = 10):
    # launch
    node_processes = launch_single_nodes(params=params)
    print_pid(node_processes)
    cpu_percent, memory_percent, user_time, system_time, total_time, num_threads = performace_test(node_processes,time_sec=run_time,enable_ouput=debug)
    print(f"cpu: {cpu_percent:.2f}  memory: {memory_percent:.4f}")
    print(f"threads: {num_threads}  user_time: {user_time:.3f}s  system_time: {system_time:.3f}s  total_time: {total_time:.3f}s")
    print(f"user%: {user_time/run_time*100:.1f}%  system%: {system_time/run_time*100:.1f}%")
    for p in node_processes:
        p.kill()

def main():
    # parameters
    test_params={}
    test_params["enable_output_delay"]=False
    test_params["enable_output_address"]=False
    test_params["publisher_num"] = 100
    test_params["subscriber_num"] = 1
    # 1000 / 10 = 100ms
    test_params["rate"]= 10
    test_params["point_num"]= 100
    run_time = 20

    killall()

    print("pub_num: ", test_params["publisher_num"])
    print("sub_num: ", test_params["subscriber_num"])
    print("period_ms: ", 1000/test_params["rate"])
    print("point_num: ", test_params["point_num"])

    # case1
    #print("case 1: standalone publisher and standalone subscriber")
    #test_standalone_nodes(test_params, run_time=run_time)
    # case2
    print("case 2: composed publisher and composed subscriber with a multi-threaded-executor")
    test_params["use_dedicated_executors"]=False
    test_composed_nodes(test_params, run_time=run_time)
    # case3
    print("case 3: composed publisher and composed subscriber with multiple single-threaded-executor")
    test_params["use_dedicated_executors"]=True
    test_composed_nodes(test_params, run_time=run_time)
    # case 4
    print("case 4: all publisher and subscriber with a single-threaded-executor")
    # test_params["use_dedicated_executors"]=True
    # test_params["single_threaded_executor"]=True
    test_single_nodes(test_params, run_time=run_time)

if __name__ == "__main__":
    exit(main())
