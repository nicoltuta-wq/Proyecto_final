from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
from os.path import join

def generate_launch_description():
    pkg = get_package_share_directory('basic_dif_bot_description')

    use_sim_time = LaunchConfiguration('use_sim_time', default='true')

    slam_node = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',   # modo ASÍNCRONO — más robusto
        name='slam_toolbox',
        output='screen',
        parameters=[
            join(pkg, 'config', 'slam_toolbox_params.yaml'),
            {'use_sim_time': use_sim_time}
        ],
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        slam_node,
    ])