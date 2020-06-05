'''

@author: thiago
'''
from sqlalchemy import create_engine
from sqlalchemy.orm import scoped_session, sessionmaker
import logging

from .models import Base

log = logging.getLogger(__name__)

def connect(dbstr):
    engine = create_engine(dbstr, echo = False)
    connection = engine.connect()

    Base.metadata.create_all(engine)
    Session = scoped_session(sessionmaker(autocommit=False,
                                          autoflush=False,
                                          bind=engine))

    return engine, Session
##
