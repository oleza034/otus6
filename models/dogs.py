from pydantic import BaseModel, AnyHttpUrl, field_validator



class BaseDog(BaseModel):
    """Base class for all dogs models"""
    status: str

    @field_validator("status")
    @classmethod
    def check_status(cls, value):
        valid_values = ['success', 'error']
        if value in valid_values or value is None:
            return value
        raise ValueError(f'Значение поля status должно быть {" или ".join(valid_values)}')


class AllBreeds(BaseDog):
    """Specific data model for AllBreeds API response"""
    message:   dict

    @field_validator('message')
    @classmethod
    def check_message(cls, message):
        if not message or all(
                isinstance(values, list) and (
                    not values
                    or all(isinstance(value, str) for value in values)
                )
                for values in message.values()
        ):
            return message
        raise ValueError('Неверный тип поля message')


class RandomImage(BaseDog):
    """Specific data model for RandomImage API response"""
    message:   AnyHttpUrl


class ByBreed(BaseDog):
    """Note that get_breeds in this class requires certain breed param"""
    message:   list

    @field_validator('message')
    @classmethod
    def check_message(cls, message):
        if not message or all(AnyHttpUrl(value) for value in message):
            return message
        raise ValueError(f'Ожидается список строк AnyHttpUrl')


class SubBreeds(BaseDog):
    message:   list

    @field_validator('message')
    @classmethod
    def check_message(cls, message):
        if not message or all(
            isinstance(value, str)
            for value in message
        ):
            return message
        raise ValueError(f'Ожидается список названий пород собак')


class RandomBreed(BaseDog):
    message:   AnyHttpUrl


class WrongDog(BaseDog):
    message: str
    code: int
