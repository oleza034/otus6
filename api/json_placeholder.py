import pydantic
import re
from api.api import get
from pydantic import BaseModel, EmailStr, AnyHttpUrl

BASE_URL = 'https://jsonplaceholder.typicode.com'


class User(BaseModel):
    class Address(BaseModel):
        class Geo(BaseModel):
            lat: str
            lng: str

            @pydantic.field_validator('lat')
            @classmethod
            def validate_lat(cls, value):
                try:
                    number = float(value)
                except ValueError:
                    raise pydantic.ValidationError('Latitude must be a string with number')
                if -90 <= number <= 90:
                    return value
                raise pydantic.ValidationError('Latitude must be between -90 and 90 degrees')

            @pydantic.field_validator('lng')
            @classmethod
            def validate_lng(cls, value):
                try:
                    number = float(value)
                except ValueError:
                    raise pydantic.ValidationError('Longitude must be a string with number')
                if -180 <= number <= 180:
                    return value
                raise pydantic.ValidationError('Longitude must be between -180 and 180 degrees')

        street: str
        suite: str
        city: str
        zipcode: str
        geo: Geo

        @pydantic.field_validator('zipcode')
        @classmethod
        def validate_zipcode(cls, value):
            if value[:5].isdigit():
                return value
            raise pydantic.ValidationError('Zipcode must be a string with 5 digits')

    class Company(BaseModel):
        name: str
        catchPhrase: str
        bs: str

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
        raise pydantic.ValidationError('Phone number must be between 7 and 20 digits')

    @pydantic.field_validator('website')
    @classmethod
    def validate_website(cls, value):
        val = f'https://{value}/' if '.' in value and '/' not in value else None
        if not val:
            raise pydantic.ValidationError('Website must contain domain name without protocol')
        try:
            AnyHttpUrl(val)
            return value
        except ValueError:
            raise pydantic.ValidationError('Website must contain domain name without protocol')

    @pydantic.field_validator('name')
    @classmethod
    def validate_name(cls, value):
        if match := re.search(r'[\w. -]+', value):
            if match.group(0) == value:
                return value
        raise pydantic.ValidationError('Name must contain only letters, numbers, or space')


class Post(BaseModel):
    userId: int
    id: int
    title: str
    body: str


class Comment(BaseModel):
    postId: int
    id: int
    name: str
    email: EmailStr
    body: str


class Album(BaseModel):
    userId: int
    id: int
    title: str


class Photo(BaseModel):
    albumId: int
    id: int
    title: str
    url: AnyHttpUrl
    thumbnailUrl: AnyHttpUrl


def get_users(user_id=None, status=200):
    url = f'{BASE_URL}/users'
    if user_id:
        url += f'/{user_id}'
    response = get(url, status=status, force_json=True)
    if status == 200:
        return User(**response) if user_id else [User(**r) for r in response]
    return response


def get_posts(post_id=None, user_id=None, params=None, status=200):
    """
    GET /posts works in 4 ways:
    1. GET /posts - lists all posts
    2. GET /posts/{post_id} - retrieves a single post by its id
    3. GET /users/{user_id}/posts - retrieves a specific user posts
    4. GET /posts with params where params = {'userId': {user_id}} - retrieves a specific user's posts
    """
    if post_id is not None:
        url = f'{BASE_URL}/posts/{post_id}'
    elif user_id is not None:
        url = f'{BASE_URL}/users/{user_id}/posts'
    else:
        url = f'{BASE_URL}/posts'
    response = get(url, params=params, status=status, force_json=True)
    if status == 200:
        return Post(**response) if post_id else [Post(**r) for r in response]
    return response


def get_comments(comment_id=None, post_id=None, params=None, status=200):
    """
    GET /comments works in 4 ways:
    1. GET /comments - lists all comments
    2. GET /comments/{comment_id} - retrieves a single comment by its id
    3. GET /posts/{post_id}/comments - retrieves comments on specific post
    4. GET /comments with params where params = {'postId': {post_id}} - retrieves comments on specific post
    """
    if comment_id is not None:
        url = f'{BASE_URL}/comments/{comment_id}'
    elif post_id is not None:
        url = f'{BASE_URL}/posts/{post_id}/comments'
    else:
        url = f'{BASE_URL}/comments'
    response = get(url, params=params, status=status, force_json=True)
    if status == 200:
        return Comment(**response) if comment_id else [Comment(**r) for r in response]
    return response


def get_albums(album_id=None, user_id=None, params=None, status=200):
    """
    GET /albums works in 4 ways:
    1. GET /albums - lists all albums
    2. GET /albums/{album_id} - retrieves a single album by its id
    3. GET /users/{user_id}/albums - retrieves a specific user albums
    4. GET /albums with params where params = {'userId': {user_id}} - retrieves a specific user's albums
    """
    if album_id is not None:
        url = f'{BASE_URL}/albums/{album_id}'
    elif user_id is not None:
        url = f'{BASE_URL}/users/{user_id}/albums'
    else:
        url = f'{BASE_URL}/albums'
    response = get(url, params=params, status=status, force_json=True)
    if status == 200:
        return Album(**response) if album_id else [Album(**r) for r in response]
    return response


def get_photos(photo_id=None, album_id=None, params=None, status=200):
    """
    GET /photos works in 4 ways:
    1. GET /photos - lists all photos
    2. GET /photos/{photo_id} - retrieves a single photo by its id
    3. GET /albums/{album_id}/photos - retrieves photos in specific album
    4. GET /photos with params where params = {'albumId': {album_id}} - retrieves photos in specific album
    """
    if photo_id is not None:
        url = f'{BASE_URL}/photos/{photo_id}'
    elif album_id is not None:
        url = f'{BASE_URL}/albums/{album_id}/photos'
    else:
        url = f'{BASE_URL}/photos'
    response = get(url, params=params, status=status, force_json=True)
    if status == 200:
        return Photo(**response) if photo_id else [Photo(**r) for r in response]
    return response
