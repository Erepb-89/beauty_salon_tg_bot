from aiogram.fsm.state import State, StatesGroup


class BookingRequest(StatesGroup):
    waiting_for_message = State()


class AdminAddItem(StatesGroup):
    choosing_type = State()       # service / product
    choosing_category = State()   # выбор существующей или новой категории
    new_category_name = State()   # если нужна новая категория
    new_category_emoji = State()
    entering_name = State()
    entering_description = State()
    entering_price = State()
    entering_duration = State()   # только для услуги
    entering_photo = State()      # опционально


class AdminEditItem(StatesGroup):
    choosing_field = State()
    entering_value = State()
