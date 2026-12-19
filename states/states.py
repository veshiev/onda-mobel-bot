from aiogram.fsm.state import StatesGroup, State

class NewCategoryStates(StatesGroup):
    name_category = State()
    type_category = State()
    description_category = State()

class NewFurnitureStates(StatesGroup):
    category = State()
    subtype = State()
    description = State()
    photos = State()

class RemoveFurnitureStates(StatesGroup):
    select_furniture = State()

class CooperationStates(StatesGroup):
    message = State()
