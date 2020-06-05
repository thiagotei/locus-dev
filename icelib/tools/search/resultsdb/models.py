'''

@author: thiago
'''

from sqlalchemy import Column, Integer, Float, String, DateTime, func, \
                    ForeignKey
from sqlalchemy.ext.declarative  import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import logging

Base = declarative_base()

log = logging.getLogger(__name__)

class Search(Base):
    __tablename__ = 'searches'

    id = Column(Integer, primary_key=True)

    hostname = Column(String(18), default="N/A")
    locusfilename = Column(String, default="N/A")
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
    __tablename__ = 'variants'

    id = Column(Integer, primary_key=True)
    searchid = Column(Integer, ForeignKey('searches.id'))

    timestamp = Column(DateTime(timezone=True), default=func.now())
    cfgid = Column(Integer, default=None)

    search = relationship("Search", back_populates = "variants")
####

class Experiment(Base):
    __tablename__ = 'experiments'

    id = Column(Integer, primary_key=True)
    variantid = Column(Integer, ForeignKey('variants.id'))

    metric = Column(Float, default=float('inf'))
    variant = relationship("Variant", back_populates="experiments")
####

Search.variants = relationship("Variant",
                               order_by=Variant.id,
                               back_populates="search")

Variant.experiments = relationship("Experiment",
                                   order_by=Experiment.id,
                                   back_populates="variant") 

