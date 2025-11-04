#!/usr/bin/env python3
"""Setup script for FM Agent CLI."""

from setuptools import setup, find_packages
import os
from pathlib import Path

# Read requirements
def read_requirements():
    with open("requirements.txt", "r") as f:
        return [line.strip() for line in f if line.strip() and not line.startswith("#")]

# Read README
def read_readme():
    with open("README.md", "r", encoding="utf-8") as f:
        return f.read()

setup(
    name="fm-agent-cli",
    version="0.1.0",
    description="FM Agent CLI - Interactive coding assistant like Claude Code or OpenHands",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    author="FM Agent Team",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    include_package_data=True,
    install_requires=read_requirements(),
    entry_points={
        "console_scripts": [
            "fm-agent=fm_agent_cli:main",
            "fmagent=fm_agent_cli:main",
        ],
    },
    extras_require={
        "dev": [
            "pytest>=8.0.0",
            "pytest-asyncio>=0.23.0",
            "pytest-mock>=3.12.0",
            "pytest-cov>=4.0.0",
            "black",
            "isort",
            "flake8",
        ],
    },
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
    ],
    keywords="ai agent cli coding assistant openhands claude-code",
)