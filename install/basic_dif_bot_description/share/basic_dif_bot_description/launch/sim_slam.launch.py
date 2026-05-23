from os.path import join
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    pkg = get_package_share_directory('basic_dif_bot_description')

    use_ros2_control = LaunchConfiguration('use_ros2_control', default='true')
    world = LaunchConfiguration('world', default=join(pkg, 'worlds', 'my_world.sdf'))

    robot_description = Command([
        'xacro ', join(pkg, 'urdf', 'robot_gz.urdf.xacro'),
        ' use_ros2_control:=', use_ros2_control
    ])

    # 1. Robot State Publisher — con use_sim_time
    rsp = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': ParameterValue(robot_description, value_type=str),
            'use_sim_time': True
        }]
    )

    # 2. Gazebo — arranca con simulación en play (-r)
    gz = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            join(get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={'gz_args': [world, ' -r']}.items()
    )

    # 3. Clock bridge — PRIMERO, sin use_sim_time (él ES la fuente del clock)
    clock_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='clock_bridge',
        arguments=['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'],
        parameters=[{'use_sim_time': False}],
        output='screen'
    )

    # 4. Spawn robot
    spawn = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-topic', '/robot_description', '-name', 'dif_bot', '-z', '0.25']
    )

    # 5. Fix: Ignition Gazebo genera el frame_id del lidar como
    #    'dif_bot/base_link/lidar_sensor' en lugar de 'lidar_link'.
    #    Este static transform los conecta para que SLAM Toolbox
    #    pueda publicar el TF map -> odom correctamente.
    lidar_frame_fix = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='lidar_frame_fix',
        arguments=['0', '0', '0', '0', '0', '0', 'lidar_link', 'dif_bot/base_link/lidar_sensor'],
        parameters=[{'use_sim_time': True}]
    )

    # 6. Sensor bridge — con use_sim_time para sincronizar timestamps
    sensor_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='sensor_bridge',
        arguments=[
            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            '/imu@sensor_msgs/msg/Imu[gz.msgs.IMU',
            '/camera/depth/image_raw@sensor_msgs/msg/Image[gz.msgs.Image',
            '/camera/depth/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo',
            '/camera/depth/image_raw/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked',
        ],
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    # 7. Controladores
    load_jsb = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster', '--controller-manager', '/controller_manager'],
        output='screen'
    )

    load_diff = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['diff_drive_controller', '--controller-manager', '/controller_manager'],
        output='screen'
    )

    # 8. Puente Directo de Nav2 a Gazebo (Bypass absoluto)
    nav_vel_relay = Node(
        package='topic_tools',
        executable='relay',
        name='nav_vel_relay',
        arguments=['/cmd_vel_unstamped', '/diff_drive_controller/cmd_vel'],
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    # 9. SLAM Toolbox — sin EKF, solo necesita odom->base_link del diff_drive
    #slam = Node(
     #   package='slam_toolbox',
      #  executable='async_slam_toolbox_node',
      #  name='slam_toolbox',
      #  output='screen',
      #  parameters=[
      #      join(pkg, 'config', 'slam_toolbox_params.yaml'),
      #      {'use_sim_time': True}
      #  ]
    #)

    return LaunchDescription([
        DeclareLaunchArgument('use_ros2_control', default_value='true'),
        DeclareLaunchArgument('world', default_value=join(pkg, 'worlds', 'my_world.sdf')),

        gz,                                               # t=0  Gazebo
        clock_bridge,                                     # t=0  Clock bridge
        rsp,                                              # t=0  Robot State Publisher

        TimerAction(period=3.0,  actions=[spawn]),        # t=3  Spawn robot
        TimerAction(period=4.0,  actions=[lidar_frame_fix]),  # t=4  Fix frame lidar
        TimerAction(period=5.0,  actions=[sensor_bridge]),# t=5  Sensores
        TimerAction(period=7.0,  actions=[load_jsb]),     # t=7  Joint state broadcaster
        TimerAction(period=9.0,  actions=[load_diff]),    # t=9  Diff drive controller
        TimerAction(period=11.0, actions=[nav_vel_relay]),# t=11 Nav vel relay
        #TimerAction(period=14.0, actions=[slam]),         # t=14 SLAM Toolbox (al final)
    ])
