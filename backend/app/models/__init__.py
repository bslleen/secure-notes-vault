from sqlalchemy.orm import declarative_base

# Shared declarative base. Future model modules (note.py, user.py, ...) will
# import this Base and define classes against it; database.py's
# Base.metadata.create_all() then picks up every model that has been
# imported somewhere by the time the app starts.
Base = declarative_base()
