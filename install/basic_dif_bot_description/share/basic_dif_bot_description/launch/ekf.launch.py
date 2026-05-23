from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    pkg_path = get_package_share_directory('basic_dif_bot_description')

    ekf_node = Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_filter_node',
        output='screen',
        parameters=[
            os.path.join(pkg_path, 'config', 'ekf.yaml'),
            {'use_sim_time': True}   # ← solo aquí, no en el yaml
        ],
        remappings=[
            ('odometry/filtered', '/odometry/filtered'),
        ]
    )

    return LaunchDescription([ekf_node])