#!/usr/bin/python3
import time
from my_utils import * 

def print_pid(node_processes):
    print("pid: ", end=" ")
    for p in node_processes:
        print(p.pid, end=" ")
    print()

# test standalone nodes
def test_standalone_nodes(params = {},debug = False):
    # launch
    node_processes = launch_standalone_nodes(pub_num=params["publisher_num"],sub_num=params["subscriber_num"],params=params)
    print_pid(node_processes)
    cpu_percent,memory_percent = performace_test(node_processes,time_sec=10,enable_ouput=debug)
    print("cpu:",cpu_percent,"memory:", memory_percent)
    for p in node_processes:
        p.kill()

# test composition nodes
def test_composed_nodes(params = {},debug = False):
    # launch
    node_processes = launch_composed_nodes(params=params)
    print_pid(node_processes)
    cpu_percent,memory_percent = performace_test(node_processes,time_sec=10,enable_ouput=debug)
    print("cpu:",cpu_percent,"memory:", memory_percent)
    for p in node_processes:
        p.kill()

# test single nodes
def test_single_nodes(params = {},debug = False):
    # launch
    node_processes = launch_single_nodes(params=params)
    print_pid(node_processes)
    cpu_percent,memory_percent = performace_test(node_processes,time_sec=10,enable_ouput=debug)
    print("cpu:",cpu_percent,"memory:", memory_percent)
    for p in node_processes:
        p.kill()

def main():
    # parameters
    test_params={}
    test_params["enable_output_delay"]=False
    test_params["enable_output_address"]=False
    test_params["publisher_num"] = 1
    test_params["subscriber_num"] = 100
    # 1000 / 10 = 100ms
    test_params["rate"]= 10
    test_params["point_num"]= 100

    killall()

    print("pub_num: ", test_params["publisher_num"])
    print("sub_num: ", test_params["subscriber_num"])
    print("period_ms: ", 1000/test_params["rate"])
    print("point_num: ", test_params["point_num"])

    # case1
    print("case 1: standalone publisher and standalone subscriber")
    test_standalone_nodes(test_params)
    # case2
    print("case 2: composed publisher and composed subscriber with a multi-threaded-executor")
    test_params["use_dedicated_executors"]=False
    test_composed_nodes(test_params)
    # case3
    print("case 3: composed publisher and composed subscriber with multiple single-threaded-executor")
    test_params["use_dedicated_executors"]=True
    test_composed_nodes(test_params)
    # case 4
    print("case 4: all publisher and subscriber with a single-threaded-executor")
    # test_params["use_dedicated_executors"]=True
    # test_params["single_threaded_executor"]=True
    test_single_nodes(test_params)

if __name__ == "__main__":
    exit(main())