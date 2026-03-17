from launch import LaunchDescription
from launch.actions import ExecuteProcess, TimerAction
from launch_ros.actions import Node
from launch.substitutions import PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    robot_path = get_package_share_directory('robot_simulation')
    urdf_file = os.path.join(robot_path, 'urdf', 'robot.urdf')
    pkg_share = FindPackageShare('robot_simulation')
    
    world_file = PathJoinSubstitution([
        pkg_share,
        'worlds',
        'maze1.world'
    ])

    # 1. Khởi động Gazebo Sim (Thêm -r để tự động Play)
    gazebo_sim = ExecuteProcess(
        cmd=['gz', 'sim', '-r', world_file],
        output='screen'
    )

    # 2. Spawn robot sử dụng node chính thức của ros_gz_sim
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-name', 'my_robot',
            '-file', urdf_file,
            '-x', '0', '-y', '0', '-z', '0.1' 
        ],
        output='screen'
    )

    # 3. Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': open(urdf_file).read(),
            'use_sim_time': True
        }],
        output='screen'
    )

    # 4. Bridge tổng hợp cho tất cả sensor (Camera, IMU, Laser)
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/camera/image_raw@sensor_msgs/msg/Image@gz.msgs.Image',
            '/base_imu@sensor_msgs/msg/Imu@gz.msgs.IMU',
            '/scan_front_raw@sensor_msgs/msg/LaserScan@gz.msgs.LaserScan',
            '/scan_rear_raw@sensor_msgs/msg/LaserScan@gz.msgs.LaserScan'
        ],
        output='screen'
    )

    # 5. Các Spawner Controller với Delay để tránh lỗi Timeout
    
    # Joint State Broadcaster (Chạy sau 2 giây)
    joint_state_broadcaster = TimerAction(
        period=2.0,
        actions=[
            Node(
                package="controller_manager",
                executable="spawner",
                arguments=["joint_state_broadcaster", "--ros-args", "-p", "use_sim_time:=true"],
            )
        ]
    )

    # Mobile Base Controller (Chạy sau 5 giây)
    delayed_mob_controller = TimerAction(
        period=5.0,
        actions=[
            Node(
                package="controller_manager",
                executable="spawner",
                arguments=["mobile_base_controller", "--ros-args", "-p", "use_sim_time:=true"],
            )
        ]
    )

    # IMU Sensor Broadcaster (Chạy sau 7 giây)
    delayed_imu_controller = TimerAction(
        period=7.0,
        actions=[
            Node(
                package="controller_manager",
                executable="spawner",
                arguments=["imu_sensor_broadcaster", "--ros-args", "-p", "use_sim_time:=true"],
            )
        ]
    )

    return LaunchDescription([
        gazebo_sim,
        robot_state_publisher,
        spawn_robot,
        bridge,
        joint_state_broadcaster,
        delayed_mob_controller,
        delayed_imu_controller
    ])