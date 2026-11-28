from glob import glob
import os

from setuptools import find_packages, setup

package_name = 'gesture_bot'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch/'), glob('launch/*launch.[pxy][yma]*')),
        (os.path.join('share', package_name, 'config/'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'description/'), glob('description/*')),
        (os.path.join('share', package_name, 'worlds/'), glob('worlds/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='adios',
    maintainer_email='93179417+adios-07@users.noreply.github.com',
    description='Drive a simulated skid-steer robot with hand gestures seen through a webcam.',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'ges_controller = gesture_bot.ges_controller:main',
        ],
    },
)
