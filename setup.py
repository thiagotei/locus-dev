from setuptools import setup

setup(
    name='ice',
    version='0.0.0',
    url='https://bitbucket.org/xpacc-dev/ice/wiki/Home',
    license='',
    author='Thiago Teixeira:',
    author_email='tteixei2@illinois.edu',
    description='Pre-processing and optimization search space tool for program autotuning',
    #long_description=read_md('README.md'),
    packages=['ice-locus-opentuner', 'ice-locus'],
    install_requires=required,
)
