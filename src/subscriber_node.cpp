// Copyright 2016 Open Source Robotics Foundation, Inc.
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

#include "ros2_topic_performance/subscriber_node.hpp"

#include <cstdio>
#include <memory>
#include <string>
#include <utility>
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/string.hpp"

namespace ros2_topic_performance
{

SubscriberNode::SubscriberNode(rclcpp::NodeOptions options, int topic_num)
: Node("subscriber", options)
{
  declare_parameter("enable_output_address", false);
  declare_parameter("enable_output_delay", false);
  get_parameter("enable_output_address", enable_output_address_);
  get_parameter("enable_output_delay", enable_output_delay_);

  // 创建独立的 Reentrant Callback Group，允许并行执行
  callback_group_ = this->create_callback_group(
    rclcpp::CallbackGroupType::Reentrant);

  topic_name_ = "topic" + std::to_string(topic_num);
  
  // 创建 subscription 选项并指定 callback group
  auto sub_options = rclcpp::SubscriptionOptions();
  sub_options.callback_group = callback_group_;
  subscription_ = create_subscription<geometry_msgs::msg::PolygonStamped>(
    topic_name_,
    10,
    [this](geometry_msgs::msg::PolygonStamped::SharedPtr msg) {
      this->count_++;
      RCLCPP_INFO(this->get_logger(), "sub topic_name:%s, count: %d\n", this->topic_name_.c_str(), this->count_);
	    //
      auto cur_time = this->now();
      if(enable_output_address_){
        RCLCPP_INFO(this->get_logger(), "Received message: '%8.5f', address: 0x%lx\n",
          msg->polygon.points[0].x, reinterpret_cast<std::uintptr_t>(msg.get()));
      }
      //printf latency
      if(enable_output_delay_){
        auto diff = cur_time - msg->header.stamp;
        auto delay = 0.001 * diff.nanoseconds();
        recv_num_ ++;
        avg_delay_us_ = avg_delay_us_ + (delay-avg_delay_us_)/recv_num_;
        min_delay_us_ = std::min(delay, min_delay_us_);
        max_delay_us_ = std::max(delay, max_delay_us_);
        RCLCPP_INFO(this->get_logger(), "delay info: cur[%.3f],avg[%.3f],min[%.3f],max[%.3f]x\n",
            delay,avg_delay_us_,min_delay_us_,max_delay_us_);
        //min_delay_us_;
      }
    },
    sub_options);
}

}

#include "rclcpp_components/register_node_macro.hpp"

// Register the component with class_loader.
// This acts as a sort of entry point, allowing the component to be discoverable when its library
// is being loaded into a running process.
RCLCPP_COMPONENTS_REGISTER_NODE(ros2_topic_performance::SubscriberNode)
