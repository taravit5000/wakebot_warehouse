import os
from glob import glob

from setuptools import find_packages, setup

package_name = "my_robot"
programs = sorted(os.path.splitext(os.path.basename(f))[0] for f in glob("my_robot/[a-z]*.py") if "position" not in f)

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    extras_require={"test": ["pytest"]},
    zip_safe=True,
    maintainer="Your name",
    maintainer_email="you@example.com",
    description="Your own package: six small programs for the robot, ready for your code",
    license="Apache-2.0",
    # ros2 run my_robot NAME   starts the function main() in this file. A new file in the folder my_robot is found by itself
    entry_points={
        "console_scripts": [f"{name} = my_robot.{name}:main" for name in programs],
    },
)
