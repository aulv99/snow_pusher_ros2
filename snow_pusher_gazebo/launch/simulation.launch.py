import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    AppendEnvironmentVariable,
    DeclareLaunchArgument,
    IncludeLaunchDescription,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')
    pkg_snow_gazebo = get_package_share_directory('snow_pusher_gazebo')
    pkg_snow_description = get_package_share_directory('snow_pusher_description')

    world_file = os.path.join(pkg_snow_gazebo, 'worlds', 'kotipiha.sdf')
    xacro_file = os.path.join(pkg_snow_description, 'urdf', 'snow_pusher.urdf.xacro')

    x_arg = DeclareLaunchArgument('x', default_value='-8.0', description='Spawn X coordinate')
    y_arg = DeclareLaunchArgument('y', default_value='-12.0', description='Spawn Y coordinate')
    z_arg = DeclareLaunchArgument('z', default_value='7.5', description='Spawn Z coordinate')
    yaw_arg = DeclareLaunchArgument('yaw', default_value='0.0', description='Spawn yaw angle')

    set_gz_resource_path = AppendEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=os.path.dirname(pkg_snow_description),
    )

    robot_description = ParameterValue(
        Command(['xacro ', xacro_file]),
        value_type=str,
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': True,
        }],
    )

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={'gz_args': f'-r "{world_file}"'}.items(),
    )

    # Bridge /clock, /cmd_vel, /odom, and /tf between Gazebo and ROS 2
    gz_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
            '/model/snow_pusher/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist',
            '/model/snow_pusher/odometry@nav_msgs/msg/Odometry[gz.msgs.Odometry',
            '/model/snow_pusher/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V',
            '/gnss/fix@sensor_msgs/msg/NavSatFix[gz.msgs.NavSat',
            '/imu@sensor_msgs/msg/Imu[gz.msgs.IMU',
            '/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model',
            '/plow/height_cmd@std_msgs/msg/Float64]gz.msgs.Double',
            '/plow/angle_cmd@std_msgs/msg/Float64]gz.msgs.Double',
        ],
        remappings=[
            ('/model/snow_pusher/cmd_vel', '/cmd_vel'),
            ('/model/snow_pusher/odometry', '/odom'),
            ('/model/snow_pusher/tf', '/tf'),
        ],
        output='screen',
    )

    spawn_entity = Node(
        package='ros_gz_sim',
        executable='create',
        output='screen',
        arguments=[
            '-topic', 'robot_description',
            '-name', 'snow_pusher',
            '-x', LaunchConfiguration('x'),
            '-y', LaunchConfiguration('y'),
            '-z', LaunchConfiguration('z'),
            '-Y', LaunchConfiguration('yaw'),
        ],
    )

    return LaunchDescription([
        x_arg,
        y_arg,
        z_arg,
        yaw_arg,
        set_gz_resource_path,
        robot_state_publisher,
        gazebo,
        gz_bridge,
        spawn_entity,
    ])
