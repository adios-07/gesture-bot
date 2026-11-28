import os

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution

from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    package_name = 'gesture_bot'
    pkg_share_dir = FindPackageShare('gesture_bot')

    launch_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                pkg_share_dir, 
                'launch', 
                'launch_sim.launch.py'
                ])
        )
    )

    gesture_controller_node = Node(
        package=package_name,
        executable='ges_controller',
        name='gesture_controller',
        output='screen',
        parameters=[{
            'use_sim_time': True
        }]
    )

    return LaunchDescription([
        launch_sim,
        gesture_controller_node,
    ])
