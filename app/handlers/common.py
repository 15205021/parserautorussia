from aiogram import Dispatcher, types
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup


class SetState(StatesGroup):
    waiting_search = State()


async def cmd_start(message: types.Message):
    await message.answer('Привет! Я могу быстрее всех уведомить Вас о новой машине. Я слежу за обновлениями с популярных сайтов!\n'
                         'Чтобы начать следить за обновлениями, вызовите команду <b>/search</b>. Вы можете следить либо за всеми объявлениями, либо за конкретным запросом.\n'
                         'Параметры запроса указываются через пробел, например: Lada привод задний бензин. Если будет совпадение, бот сразу пришлёт вам объявление и его источник.\n'
                         'Если нужно указать несколько запросов, то вызовите ещё раз команду /start. Удачи!',
                         reply_markup=types.ReplyKeyboardRemove())
    await SetState.waiting_search.set()


async def cmd_stop(message: types.Message, state: FSMContext):
    await state.finish()
    await message.answer('До скорых встреч!', reply_markup=types.ReplyKeyboardRemove())


def register_handlers_common(dp: Dispatcher):
    dp.register_message_handler(cmd_start, commands='start', state='*')
    dp.register_message_handler(cmd_stop, commands='stop', state='*')
