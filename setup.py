from setuptools import setup, find_packages

setup(
    name='ice',
    version='1.1.2',
    url='https://bitbucket.org/xpacc-dev/ice/wiki/Home',
    license='',
    author='Thiago S F X Teixeira:',
    author_email='tteixei2@illinois.edu',
    description='A System for Program Optimization.',
    #long_description=read_md('README.md'),
    packages=find_packages(),
    package_data={
      '': ['*.g'],
    },
    #entry_points={
      ##'console_scripts': [
        #'ice-locus = ice-locus.__main__:main']},
    scripts=[
      'bin/ice-locus.py',
      'bin/ice-locus-opentuner.py',
      'bin/ice-yaml-opentuner.py',
      'bin/ice-yaml-hyperopt.py',
      'bin/ice-locus-opentuner-loredb.py'
    ],
)
