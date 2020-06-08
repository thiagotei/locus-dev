'''

@author: thiago
'''

import logging
from sqlalchemy import Column, Integer, Float, String, DateTime, func, \
                    ForeignKey
from sqlalchemy.ext.declarative  import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
from pickle import dumps, loads
from gzip import zlib


log = logging.getLogger(__name__)

class CompressedPickler(object):
    @classmethod
    def dumps(cls, obj, protocol=2):
        s = dumps(obj, protocol)
        sz = zlib.compress(s, 9)
        if len(sz) < len(s):
            return sz
        else:
            return s
        #
    ###

    @classmethod
    def loads(cls, string):
        try:
            s = zlib.decompress(string)
        except:
            s = string
        return loads(s)
    ###
####

class Base():
    id = Column(Integer, primary_key=True)
####

Base = declarative_base(cls=Base)

class _Meta(Base):
    """ meta table to track current version """
    __tablename__ = '_meta'
    db_version = Column(String(128))

    @classmethod
    def has_version(cls, session, version):
        try:
            session.flush()
            session.query(_Meta).filter_by(db_version=version).one()
            return True
        except sqlalchemy.orm.exc.NoResultFound:
            return False
    ###

    @classmethod
    def get_version(cls, session):
        try:
            session.flush()
            x = session.query(_Meta).one()
            return x.db_version
        except sqlalchemy.orm.exc.NoResultFound:
            return None
    ###

    @classmethod
    def add_version(cls, session, version):
        if not cls.has_version(session, version):
            session.add(_Meta(db_version=version))
        #
    ###
###

class Search(Base):
    """Search is based on a Locus file (opt space). 
       Involves multiples variants execution.
    """
    __tablename__ = 'searches'

    #id = Column(Integer, primary_key=True)

    hostname = Column(String(18), default="N/A")
    #locusfilename = Column(String, default="N/A")
    locusfileid = Column(Integer, ForeignKey('locusfiles.id'))
    #locusfilehash = Column(String)
    #problem = Column(String(18))
    searchtool = Column(String(16), default="N/A")
    searchtech = Column(String(64), default="N/A")
    #strategyinfo = Column(String(16))
    started_at = Column(DateTime(timezone=True))
    finished_at = Column(DateTime(timezone=True), default=None)
    #compiler = Column(String(12))
    #ccflags = Column(String)
    #searchtoolcfgid = Column(Integer)
    #searchtech
    #strategy info
    # code regions optimized
    # code regions hashes
####

class Variant(Base):
    """Variant belongs to a search and involves a configuration"""
    __tablename__ = 'variants'

    #id = Column(Integer, primary_key=True)
    searchid = Column(Integer, ForeignKey('searches.id'))
    configurationid= Column(Integer, ForeignKey('configurations.id'))

    timestamp = Column(DateTime(timezone=True), default=func.now())
    cfgid = Column(Integer, default=None)

    search = relationship("Search", back_populates = "variants")
####

class Experiment(Base):
    """Experiment belongs to a variant. A variant can have N experiments."""
    __tablename__ = 'experiments'

    #id = Column(Integer, primary_key=True)
    variantid = Column(Integer, ForeignKey('variants.id'))

    metric = Column(Float, default=float('inf'))

    variant = relationship("Variant", back_populates="experiments")
####

class LocusFile(Base):
    """Represents an optimization space."""
    __tablename__ = 'locusfiles'

    #id = Column(Integer, primary_key=True)
    hash = Column(String(64))
    locusfilename = Column(String(128))
    data = Column(PickleType(pickler=CompressedPickler))

    searches = relationship("Search", back_populates="locusfile")

    @classmethod
    def get(cls, session, fname, datav)
        try:
            session.flush()
            return (session.query(LocusFile).filter_by(hash=hashv).one())
        except sqlalchemy.orm.exc.NoResultFound:
            t = LocusFile(hash=hashv, data=datav)
            return t
        #
    ###
####

class Configuration(Base):
    """Configurantion used by N variants. """
    __tablename__ = 'configurations'

    locusfileid = Column(Integer, ForeignKey('locusfiles.id'))
    hash = Column(String(64))
    data = Column(PickleType(pickler=CompressedPickler))

    locusfile = relationship("LocusFile", back_populates="configurations")
    variants = relationship("Variant", back_populates="configuration")

    @classmethod
    def get(cls, session, hashv, datav):
        try:
            session.flush()
            return (session.query(Configuration)
                  .filter_by(hash=hashv).one())
        except sqlalchemy.orm.exc.NoResultFound:
            t = Configuration(hash=hashv, data=datav)
            session.add(t)
            return t
        #
    ###
####

LocusFile.configurations = relationship("Configuration",
                                    order_by=Configuration.id,
                                    back_populates="locusfile")

Search.variants = relationship("Variant",
                               order_by=Variant.id,
                               back_populates="search")

Search.locusfile = relationship("LocusFile",
                                order_by=LocusFile.id,
                                back_populates="searches")

Variant.experiments = relationship("Experiment",
                                   order_by=Experiment.id,
                                   back_populates="variant") 

Variant.configuration = relationship("Configuration",
                                    order_by=Configuration.id,
                                    back_populates="variants")

