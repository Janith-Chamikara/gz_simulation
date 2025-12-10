from launch import LaunchDescription
from launch.actions import ExecuteProcess, TimerAction
from launch_ros.actions import Node
from launch.substitutions import PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():

    pkg_gz_simulation = get_package_share_directory('gz_simulation')

    world_file = os.path.join(pkg_gz_simulation, 'quadcopter_teleop.sdf')
    models_path = os.path.join(pkg_gz_simulation, 'models')

    existing_gz_path = os.environ.get('GZ_SIM_RESOURCE_PATH', '')
    gz_resource_path = f"{models_path}:{existing_gz_path}" if existing_gz_path else models_path

    rviz_config = PathJoinSubstitution([
        FindPackageShare('gz_simulation'),
        'rviz',
        'lidars.rviz'
    ])

    return LaunchDescription([
        # 1. Launch Gazebo with model path
        ExecuteProcess(
            cmd=['gz', 'sim', world_file, '-r'],
            output='screen',
            shell=False,
            additional_env={'GZ_SIM_RESOURCE_PATH': gz_resource_path}
        ),

        # 2. Wait for Gazebo to initialize, then start bridges
        TimerAction(
            period=3.0,
            actions=[
                # world -> X3/base_link
                Node(
                    package='tf2_ros',
                    executable='static_transform_publisher',
                    name='tf_world_to_base',
                    arguments=[
                        '--x', '0', '--y', '0', '--z', '0',
                        '--roll', '0', '--pitch', '0', '--yaw', '0',
                        '--frame-id', 'world',
                        '--child-frame-id', 'X3/base_link'
                    ],
                    output='screen'
                ),

                # X3/base_link -> X3/lidar_top_link/lidar_top
                Node(
                    package='tf2_ros',
                    executable='static_transform_publisher',
                    name='tf_base_to_lidar_top',
                    arguments=[
                        '--x', '0', '--y', '0', '--z', '0.12',
                        '--roll', '0', '--pitch', '0.785398', '--yaw', '0',
                        '--frame-id', 'X3/base_link',
                        '--child-frame-id', 'X3/lidar_top_link/lidar_top'
                    ],
                    output='screen'
                ),

                # X3/base_link -> X3/lidar_bottom_link/lidar_bottom
                Node(
                    package='tf2_ros',
                    executable='static_transform_publisher',
                    name='tf_base_to_lidar_bottom',
                    arguments=[
                        '--x', '0', '--y', '0', '--z', '-0.05',
                        '--roll', '0', '--pitch', '-0.785398', '--yaw', '0',
                        '--frame-id', 'X3/base_link',
                        '--child-frame-id', 'X3/lidar_bottom_link/lidar_bottom'
                    ],
                    output='screen'
                ),

                # Bridge for top LIDAR
                Node(
                    package='ros_gz_bridge',
                    executable='parameter_bridge',
                    name='bridge_lidar_top',
                    arguments=[
                        '/X3/lidar/top/scan@sensor_msgs/msg/LaserScan@gz.msgs.LaserScan'
                    ],
                    output='screen'
                ),

                # Bridge for bottom LIDAR
                Node(
                    package='ros_gz_bridge',
                    executable='parameter_bridge',
                    name='bridge_lidar_bottom',
                    arguments=[
                        '/X3/lidar/bottom/scan@sensor_msgs/msg/LaserScan@gz.msgs.LaserScan'
                    ],
                    output='screen'
                ),

                # Bridge for cmd_vel (control)
                Node(
                    package='ros_gz_bridge',
                    executable='parameter_bridge',
                    name='bridge_cmd_vel',
                    arguments=[
                        '/X3/cmd_vel@geometry_msgs/msg/Twist@gz.msgs.Twist'
                    ],
                    output='screen'
                ),

                # Bridge for IMU
                Node(
                    package='ros_gz_bridge',
                    executable='parameter_bridge',
                    name='bridge_imu',
                    arguments=[
                        '/X3/imu@sensor_msgs/msg/Imu@gz.msgs.IMU'
                    ],
                    output='screen'
                ),

                # Bridge for drone pose (for tunnel map)
                Node(
                    package='ros_gz_bridge',
                    executable='parameter_bridge',
                    name='bridge_pose',
                    arguments=[
                        '/model/X3/pose@geometry_msgs/msg/PoseArray@gz.msgs.Pose_V'
                    ],
                    output='screen'
                ),
            ]
        ),

        # 3. Launch RViz2 with config
        TimerAction(
            period=5.0,
            actions=[
                Node(
                    package='rviz2',
                    executable='rviz2',
                    name='rviz2',
                    arguments=['-d', rviz_config],
                    output='screen'
                ),
            ]
        ),
    ])
