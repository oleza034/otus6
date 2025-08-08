import pydantic
import re
from pydantic import BaseModel, EmailStr, AnyHttpUrl


class Albums(BaseModel):
    id: int
    userId: int
    title: str


class Comments(BaseModel):
    id: int
    postId: int
    name: str
    email: EmailStr
    body: str


class Geo(BaseModel):
    lat: str
    lng: str

    @pydantic.field_validator('lat')
    @classmethod
    def validate(cls, value):
        try:
            number = float(value)
        except ValueError:
            raise pydantic.ValidationError('Latitude must be a string with number')
        if -90 <= number <= 90:
            return value
        raise pydantic.ValidationError('Latitude must be between -90 and 90')

    @pydantic.field_validator('lng')
    @classmethod
    def validate(cls, value):
        try:
            number = float(value)
        except ValueError:
            raise pydantic.ValidationError('Longitude must be a string with number')
        if -180 <= number <= 180:
            return value
        raise pydantic.ValidationError('Longitude must be between -180 and 180')


class Address(BaseModel):
    street: str
    suite: str
    city: str
    zipcode: str
    geo: Geo

    @pydantic.field_validator('zipcode')
    @classmethod
    def validate_zipcode(cls, value):
        if all(code.isdigit() for code in value.split('-')):
            return value
        raise pydantic.ValidationError('Zipcode must look like "12345-1234"')


class Company(BaseModel):
    name: str
    catchPhrase: str
    bs: str


class Users(BaseModel):
    id: int
    name: str
    username: str
    email: EmailStr
    address: Address
    phone: str
    website: str
    company: Company

    @pydantic.field_validator('phone')
    @classmethod
    def validate_phone(cls, value):
        number = ''.join(d for d in value if d in '0123456789')
        if 7 <= len(number) <= 20:
            return value
        raise pydantic.ValidationError('Phone must be a number with 7 to 20 digits')

    @pydantic.field_validator('website')
    @classmethod
    def validate_website(cls, value):
        val = f'https://{value}/' if '.' in value and '/' not in value else None
        if not value:
            raise pydantic.ValidationError('Website must contain domain name without protocol')
        try:
            AnyHttpUrl(val)
            return value
        except ValueError:
            raise pydantic.ValidationError('Website must be a domain name without protocol')

    @pydantic.field_validator('name')
    @classmethod
    def validate_name(cls, value):
        if match := [re.match(r'[^\d\s\W_]+(-[^\d\s\W_])?[^\d\s\W_]*\.?', v) for v in value.split(' ')]:
            if all(match) and ' '.join(m.group(0) for m in match) == value:
                return value
        raise pydantic.ValidationError('Name must contain letters and spaces only')


class Posts(BaseModel):
    id: int
    userId: int
    title: str
    body: str


class Todos(BaseModel):
    id: int
    userId: int
    title: str
    completed: bool


class Photos(BaseModel):
    id: int
    albumId: int
    title: str
    url: AnyHttpUrl
    thumbnailUrl: AnyHttpUrl
