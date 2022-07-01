from typing import Any, Optional, List, Union, AbstractSet, Dict, Mapping, Type
import abc
import inflection
from pydantic import BaseModel as PydanticBaseModel, Field, validator, schema

import logging

logger = logging.getLogger(__name__)


class BaseModel(PydanticBaseModel):
    class Config:
        allow_population_by_field_name = True


class DomainObject(BaseModel, abc.ABC):
    id: str = Field(
        alias="id", description="The globally unique id for the object instance"
    )
    name: Optional[str] = Field(description="Object name")

    @classmethod
    def object_type_id(cls):
        return inflection.underscore(cls.__name__)


class Port():
    pass

class Asset():
    pass

class Connection():
    pass