from setuptools import setup, find_packages

setup(
    name="insurance-cost-prediction-idp-ai",
    version="0.1.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="A project for predicting insurance costs and analyzing company profitability using Intelligent Document Processing (IDP) and AI automation.",
    long_description=open('README.md').read(),
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/insurance-cost-prediction-idp-ai",
    packages=find_packages(where='src'),
    package_dir={'': 'src'},
    install_requires=[
        "pandas",
        "numpy",
        "scikit-learn",
        "flask",
        "fastapi",
        "boto3",
        "opencv-python",
        "tensorflow",  # or "torch" depending on your model
        "requests",
        "pytest"
    ],
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires='>=3.6',
)