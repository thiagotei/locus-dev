'''
@author: thiago
'''
# vim: set expandtab:tabstop=4:softtabstop=4:shiftwidth=4:textwidth=80:smarttab:autoindent:

import re, os
from setuptools import setup, find_packages


PKG = "icelib"
VERSIONFILE = os.path.join(PKG, "_version.py")
verstr = "unknown"
try:
    verstrline = open(VERSIONFILE, "rt").read()
except EnvironmentError:
    pass
else:
    VSRE = r"^__version__ = ['\"]([^'\"]*)['\"]"
    mo = re.search(VSRE, verstrline, re.M)
    if mo:
        verstr = mo.group(1)
    else:
        raise RuntimeError("Unable to find version string in %s.".format(VERSIONFILE))
    #endif
#endif

setup(
    name='ice',
    version=verstr,
    url='https://bitbucket.org/xpacc-dev/ice/wiki/Home',
    license='',
    author='Thiago S F X Teixeira',
    author_email='tteixei2@illinois.edu',
    description='A System for Program Optimization.',
    #long_description=read_md('README.md'),
    packages=find_packages(),
    include_package_data=True,
    package_data={
      '': ['*.g'],
    },
    install_requires=[
        "numpy==1.15.2", # for py2.7
        "scipy==1.1.0", # for py2.7
        "pyyaml==3.12",
        "opentuner==0.8.1",
        "pycparser==2.18",
        "networkx==2.2", # for py2.7
        "hyperopt==0.1.2",
        "lark-parser==0.5.5",
        "subprocess32==3.5.3"
        #"mysqlclient==1.3.13" # Only used by Lore experiments.
    ],
    #dependency_links=[
    #    "git+https://github.com/hyperopt/hyperopt.git@1785e4d5280695b6b1e83b21ccf9c32d6999d3a3"
    #],
    #entry_points={
      ##'console_scripts': [
        #'ice-locus = ice-locus.__main__:main']},
    scripts=[
      'bin/ice-locus.py',
      'bin/ice-locus-opentuner.py',
      'bin/ice-locus-hyperopt.py',
      'bin/ice-yaml-opentuner.py',
      'bin/ice-yaml-hyperopt.py',
      'bin/ice-locus-opentuner-loredb.py'
    ],
)
