import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch_ros.actions import Node
from launch.substitutions import Command

def generate_launch_description():
    pkg_go2_desc = get_package_share_directory('go2_description')
    pkg_go2_config = get_package_share_directory('go2_config')
    
    robot_urdf = os.path.join(pkg_go2_desc, 'xacro/robot.xacro')
    ros_control_config = os.path.join(pkg_go2_config, 'config/ros_control/ros_control.yaml')

    # 1. Physics Engine (Gazebo)
    gazebo = ExecuteProcess(cmd=['gazebo', '--verbose', '-s', 'libgazebo_ros_init.so', '-s', 'libgazebo_ros_factory.so', 
                                 os.path.join(pkg_go2_config, 'worlds/default.world')], output='screen')

    # 2. Robot State Publisher (Parses Xacro)
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': Command(['xacro ', robot_urdf])}]
    )

    # 3. Spawner
    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-entity', 'go2', '-topic', '/robot_description', '-x', '0', '-y', '0', '-z', '0.5'],
        output='screen'
    )

    # 4. Controller Manager (Loads ONLY the required controllers)
    load_broadcaster = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_state_broadcaster", "-c", "/controller_manager"],
    )

    load_effort_controller = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_group_effort_controller", "-c", "/controller_manager"],
    )

    return LaunchDescription([
        gazebo,
        robot_state_publisher,
        spawn_entity,
        RegisterEventHandler(event_handler=OnProcessExit(target_action=spawn_entity, on_exit=[load_broadcaster])),
        RegisterEventHandler(event_handler=OnProcessExit(target_action=load_broadcaster, on_exit=[load_effort_controller]))
    ])