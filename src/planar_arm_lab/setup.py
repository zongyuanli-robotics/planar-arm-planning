from pathlib import Path
from setuptools import find_packages, setup

name = "planar_arm_lab"
data = [
    ("share/ament_index/resource_index/packages", ["resource/" + name]),
    ("share/" + name, ["package.xml", "LICENSE-BME"]),
]
for folder in ("urdf", "config", "launch", "rviz"):
    for directory in sorted(
        {p.parent for p in Path(folder).rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    ):
        data.append(
            (
                "share/" + name + "/" + str(directory),
                [str(p) for p in directory.iterdir() if p.is_file()],
            )
        )
setup(
    name=name,
    version="0.1.0",
    packages=find_packages(),
    data_files=data,
    package_data={name: ["student/README.md"]},
    install_requires=["setuptools"],
    zip_safe=False,
    maintainer="Course staff",
    maintainer_email="zongyuanli-robotics@users.noreply.github.com",
    description="Planar arm course lab",
    license="See retained source notices",
    entry_points={
        "console_scripts": [
            "offline = planar_arm_lab.offline:main",
            "planning_node = planar_arm_lab.planning_node:main",
        ]
    },
)
