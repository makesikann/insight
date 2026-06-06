from setuptools import setup, find_packages
import os

# Read the contents of the README file
with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="insight-osint-cli",
    version="1.0.1",
    author="InSight Developer",
    author_email="developer@example.com",
    description="InSight - Instagram Profiling AI CLI",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/InSight",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Topic :: Security",
        "Topic :: Utilities",
    ],
    python_requires=">=3.10",
    install_requires=[
        "typer>=0.12.0",
        "rich>=13.0.0",
        "instagrapi",
        "google-genai",
        "requests"
    ],
    entry_points={
        "console_scripts": [
            "insight=src.cli:app",
        ],
    },
)
