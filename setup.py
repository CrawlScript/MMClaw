from setuptools import setup, find_packages

setup(
    name="mmclaw",
    version="0.0.94-dev",

    author="Jun Hu",
    author_email="hujunxianligong@gmail.com",

    description="⚡ MMClaw: Ultra-Lightweight, Pure Python Multimodal Agent.",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/CrawlScript/MMClaw",
    
    packages=find_packages(),
    include_package_data=True,
    package_data={
        "mmclaw": ["skills/**/*", "bridge.js", "skill-kg/*"],
    },
    
    entry_points={
        "console_scripts": [
            "mmclaw=mmclaw.main:main",
        ],
    },
    
    install_requires=[
        "requests",
        "openai",
        "pyTelegramBotAPI",
        "Pillow",
        "beautifulsoup4",

        "reportlab>=4.0.0",
        "pypdf>=4.0.0",
        "qq-botpy==1.2.1",
        "apscheduler==3.11.2",
        "qrcode",
        "cryptography",
        "ddgs>=9.4; python_version >= '3.9'",
        "duckduckgo-search>=6.1,<7; python_version < '3.9'",

    ],
    extras_require={
        "all": [
            "lark-oapi==1.5.3",
            "pdfplumber>=0.11.0",
            # "playwright==1.58.0",
        ],
    },
    
    python_requires=">=3.8",
)
