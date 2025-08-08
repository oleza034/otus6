from typing import Optional
from uuid import UUID
from pydantic import BaseModel, AnyHttpUrl, field_validator, model_validator


brewery_types = (
    'bar', 'beergarden', 'brewpub', 'closed', 'contract', 'large', 'location',
    'micro', 'nano', 'planning', 'proprietor', 'regional', 'taproom'
)
states = (
    'Alabama', 'Alaska', 'Argyll', 'Arizona', 'Arkansas', 'Aveiro', 'Beja', 'Berlin', 'Blekinge', 'Bolzano',
    'Bouche du Rhône', 'Busan', 'Bute', 'California', 'Carlow', 'Chungcheongbukdo', 'Chungcheongnamdo', 'Clare',
    'Coimbra', 'Colorado', 'Connecticut', 'Cork', 'Daejeon', 'Deagu', 'Delaware', 'District of Columbia', 'Donegal',
    'Dublin', 'East Dunbartonshire', 'East Sussex', 'Faro', 'Florida', 'Galway', 'Gangwondo', 'Georgia', 'Gwangju',
    'Gyeonggido', 'Gyeongsangbukdo', 'Gyeongsangnamdo', 'Halland', 'Hawaii', 'Idaho', 'Illinois', 'Incheon', 'Indiana',
    'Iowa', 'Jejudo', 'Jeollabukdo', 'Jeollanamdo', 'Kansas', 'Kentucky', 'Kerry', 'Kildare', 'Kilkenny', 'K�rnten',
    'Laois', 'Leiria', 'Limerick', 'Lisboa', 'Longford', 'Louisiana', 'Louth', 'MIssouri', 'Maine', 'Maryland',
    'Massachusetts', 'Mayo', 'Meath', 'Michigan', 'Middle', 'Minnesota', 'Mississippi', 'Missouri', 'Monaghan',
    'Montana', 'Nebraska', 'Nevada', 'New Hampshire', 'New Jersey', 'New Mexico', 'New York', 'Nieder�sterreich',
    'North Carolina', 'North Dakota', 'Oberösterreich', 'Offaly', 'Ohio', 'Oklahoma', 'Oregon', 'Osaka', 'Pennsylvania',
    'Portalegre', 'Porto', 'Rhode Island', 'Roscommon', 'Salzburg', 'Seoul', 'Singapore', 'Sligo', 'South Carolina',
    'South Dakota', 'Steiermark', 'Tennessee', 'Texas', 'Tipperary', 'Utah', 'Vermont', 'Virginia', 'Washington',
    'Waterford', 'West Dunbartonshire', 'West Sussex', 'West Virginia', 'Westmeath', 'Wexford', 'Wicklow', 'Wisconsin',
    'Wyoming', 'dolnośląskie'
)


class SingleBrewery(BaseModel):
    id: UUID
    name: str
    brewery_type: str
    address_1: str | None
    address_2: str | None
    address_3: str | None
    city: str
    state_province: str | None
    postal_code: str
    country: str
    longitude: float | None
    latitude: float | None
    phone: str | None
    website_url: str | None
    state: str | None
    street: str | None

    @model_validator(mode='after')
    def check_related_fields(self):
        if not (self.state_province or self.state):
            raise ValueError('State must not be empty')
        if self.state_province and self.state and self.state_province != self.state:
            raise ValueError('Both state and state_province must be equal')
        return self

    @field_validator('phone')
    @classmethod
    def phone_validator(cls, value):
        allowed_symbols = '0123456789 -(),.+'
        if not value or all(s in allowed_symbols for s in value):
            return value
        raise ValueError('Phone number must contain only digits or space characters')

    @field_validator('longitude')
    @classmethod
    def longitude_validator(cls, value):
        if not value or -180 <= value <= 180:
            return value
        raise ValueError('Longitude must be between -180 and 180 degrees')

    @field_validator('latitude')
    @classmethod
    def latitude_validator(cls, value):
        if not value or -90 <= value <= 90:
            return value
        raise ValueError('Latitude must be between -90 and 90 degrees')

    @field_validator('brewery_type')
    @classmethod
    def brewery_type_validator(cls, value):
        if value in brewery_types:
            return value
        raise ValueError(f'Brewery type must be one of {", ".join(brewery_types)}')

    def __getitem__(self, item):
        if hasattr(self, item):
            return getattr(self, item)
        return None

    def __setitem__(self, key, value):
        if hasattr(self, key):
            setattr(self, key, value)
        raise ValueError(f'Wrong key {key!r}')


class MetaBrewery(BaseModel):
    total: int
    by_state: dict
    by_type: dict
    page: int
    per_page: int

    @field_validator('by_state')
    @classmethod
    def state_validator(cls, value):
        if not value or all(isinstance(k, str) and isinstance(v, int) for k, v in value.items()):
            return value
        raise ValueError('By_state must be dict with number of breweries by each state')

    @field_validator('by_type')
    @classmethod
    def type_validator(cls, value):
        if not value or all(isinstance(k, str) and isinstance(v, int) for k, v in value.items()):
            return value
        raise ValueError('By_type must be dict with # of breweries by each brewery_type')

    @field_validator('page')
    @classmethod
    def page_validator(cls, value):
        if value == 1:
            return value
        raise ValueError('Page must be equal to 1')


class WrongBrewery(BaseModel):
    message: str | None = None
    errors: Optional[dict] = None
    size: list | None = None