from typing import Optional, TypeVar, Generic
from pydantic import BaseModel, ConfigDict

from app.common.constants.response import ResponseCodes

T = TypeVar("T")


class ResponseSchemaBase(BaseModel):
    __abstract__ = True

    code: int = 200
    message: str = ''

    def custom_response(self, code: str, message: str):
        self.code = code
        self.message = message
        return self

    def success_response(self):
        self.code = ResponseCodes.SUCCESS
        self.message = 'Success'
        return self


class DataResponse(ResponseSchemaBase, BaseModel, Generic[T]):
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    data: Optional[T] = None

    def custom_response(self, code: str, message: str, data: T):
        self.code = code
        self.message = message
        self.data = data
        return self

    def success_response(self, data: T):
        self.code = ResponseCodes.SUCCESS
        self.message = 'Success'
        self.data = data
        return self


class MetadataSchema(BaseModel):
    current_page: int
    page_size: int
    total_items: int
