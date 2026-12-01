import asyncio
import os
from aiofiles import open
from aiogram import Dispatcher, types
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiohttp import ClientSession
from ..parser import fetch_async
from pathlib import Path
from .common import SetState

types_data = {
    'price': 'цены',
    'mileage': 'пробега'
}
param_base = {
    'price': False,
    'price_1': 0,
    'price_2': 10**10,
    'mileage': False,
    'mileage_1': 0,
    'mileage_2': 10**10
}
types_data_2 = {
        'price': 'Цена',
        'mileage': 'Пробег',
    }


class SetParamsForSearch(StatesGroup):
    waiting_for_params_search = State()
    waiting_for_params_filter = State()
    waiting_for_get_params_filter = State()


async def get_filter(param):
    text = ''
    used_v = []
    param_r = []
    for key, value in param.items():
        if '_' in key and key[:-2] not in used_v :
            key_s = key[:-2]
            used_v.append(key_s)
            if param[key[:-2]]:
                text += f"\n\t{types_data_2[key_s]} "
                if param[f'{key_s}_1'] != param_base[f'{key_s}_1']:
                    text += f"от {param[f'{key_s}_1']} "
                if param[f'{key_s}_2'] != param_base[f'{key_s}_2']:
                    text += f"до {param[f'{key_s}_2']}"
                elif param[f'{key_s}_1'] != param_base[f'{key_s}_1']:
                    text += ' и выше'
            param_s = f"{key_s}:{param[f'{key_s}_1']} {param[f'{key_s}_2']}"
            param_r.append(param_s)
    return text, param_r


async def keyboard_set_filter(state) -> types.InlineKeyboardMarkup:
    message_end = await state.get_data('cancel')
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton('Цена', callback_data='price'),
        types.KeyboardButton('Пробег', callback_data='mileage'),
        types.KeyboardButton('Назад', callback_data='exit')
    ]
    keyboard.add(*buttons)
    return keyboard


async def get_results(results, message):
    result = await results
    if result != 0:
        try:
            for r in result:
                await message.answer('\n'.join(r), parse_mode=types.ParseMode.HTML)
        except Exception as e:
            print(f'{e} {result}')


async def reset_data():
    path = Path.cwd() / 'app' / "data"
    for p in os.listdir(path):
        # logging.info(p)
        async with open(path / p, 'w') as f:
            await f.write('')


async def start_polling(session, state, message, param):
    await reset_data()
    while 1:
        if await state.get_data('status'):
            tasks = await fetch_async(session, message.text, param)
            for task in asyncio.as_completed(tasks):
                await get_results(task, message)
                if not await state.get_data('status'):
                    break
        else:
            break


async def start_search(message: types.Message, state: FSMContext):
    text = 'Какую машину искать?'
    filter_search = await state.get_data('filter')
    if filter_search.get('filter'):
        text += f'\nФильтр: {filter_search["filter"]}'
    if message.text.split()[0] != 'Выберите':
        await state.update_data(param=param_base)
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    buttons = [
        types.KeyboardButton('Искать всё!'),
        types.KeyboardButton('Фильтр'),
    ]
    keyboard.add(*buttons)
    await message.answer(text, reply_markup=keyboard)
    await SetParamsForSearch.waiting_for_params_search.set()


async def set_filter(message: types.Message, state: FSMContext):
    keyboard = await keyboard_set_filter(state)
    if message.text.split()[0] != 'Напишите':
        await message.delete()
        await message.answer('Выберите фильтр', reply_markup=keyboard)
    else:
        await message.edit_text('Выберите фильтр', reply_markup=keyboard)
    await SetParamsForSearch.waiting_for_params_filter.set()


async def cancel_to_start_search(call: types.CallbackQuery, state: FSMContext):
    await call.message.delete()
    await SetParamsForSearch.waiting_for_params_search.set()


async def call_filter(call: types.CallbackQuery, state: FSMContext):
    await state.update_data(cancel=call)
    param = call.data
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton('От', callback_data=f'{param}_1'),
        types.InlineKeyboardButton('До', callback_data=f'{param}_2'),
        types.InlineKeyboardButton('Назад', callback_data='cancel'),
        types.InlineKeyboardButton('Выйти', callback_data='exit')
    ]
    keyboard.add(*buttons)
    await call.message.edit_text(f'Напишите нужный диапазон {types_data[param]}', reply_markup=keyboard)


async def cancel_to_set_filter(call: types.CallbackQuery, state: FSMContext):
    await set_filter(call.message, state)
    await SetParamsForSearch.waiting_for_params_filter.set()


async def call_set_filter(call: types.CallbackQuery, state: FSMContext):
    param = call.data
    await state.update_data(end=param)
    await state.update_data(message=call.message)
    buttons = [
        types.InlineKeyboardButton('Назад', callback_data='cancel'),
        types.InlineKeyboardButton('Выйти', callback_data='exit')
    ]
    keyboard = types.InlineKeyboardMarkup().add(*buttons)
    await call.message.edit_text(f'Напишите ограничение {types_data[param[:-2]]}\nИспользуйте "k" или "m" для сокращения:'
                                 f'\n\t100k = 100 тыс.\n\t1m = 1 мил.', reply_markup=keyboard)
    await SetParamsForSearch.waiting_for_get_params_filter.set()


async def cancel_to_call_filter(call: types.CallbackQuery, state: FSMContext):
    call_end = (await state.get_data('cancel'))['cancel']
    await SetParamsForSearch.waiting_for_params_filter.set()
    await call_filter(call_end, state)


async def get_param_filter(message: types.Message, state: FSMContext):
    message_end = await state.get_data('message')
    message_end = message_end['message']
    param_name = await state.get_data('end')
    param_name = param_name['end']
    param = await state.get_data('param')
    param = param['param']
    text = message.text
    if 'k' in text:
        text = str(int(text[:text.find('k')])*10**3)
    elif 'm' in text:
        text = str(int(text[:text.find('m')])*10**6)
    param[param_name] = text
    param[param_name[:-2]] = True
    await state.update_data(param=param)
    await message.delete()
    keyboard = types.InlineKeyboardMarkup()
    buttons = [
        types.InlineKeyboardButton('Да', callback_data='cancel'),
        types.InlineKeyboardButton('Нет', callback_data='exit'),
    ]
    keyboard.add(*buttons)
    await message_end.edit_text('Вернуться к фильтру?', reply_markup=keyboard)


async def set_params_search(message: types.Message, state: FSMContext):
    await state.update_data(status=True)
    param = await get_filter((await state.get_data())['param'])
    text = 'Начинаю поиск...'
    if param[0] != '':
        text = f'Фильтр:{param[0]}\n\n'+text
    await message.answer(text, reply_markup=types.ReplyKeyboardRemove())
    async with ClientSession() as session:
        await start_polling(session, state, message, param[1])


def register_handlers_search(dp: Dispatcher):
    dp.register_message_handler(start_search, commands='search', state=SetState.waiting_search)
    dp.register_message_handler(set_filter, text='Фильтр', state=SetParamsForSearch.waiting_for_params_search)
    dp.register_callback_query_handler(cancel_to_start_search, text='exit',
                                       state='*')
    dp.register_callback_query_handler(cancel_to_set_filter, text='cancel',
                                       state=SetParamsForSearch.waiting_for_params_filter)
    dp.register_message_handler(set_params_search, state=SetParamsForSearch.waiting_for_params_search)
    dp.register_callback_query_handler(call_filter, text=['price', 'mileage'],
                                       state=SetParamsForSearch.waiting_for_params_filter)
    dp.register_callback_query_handler(cancel_to_call_filter, text='cancel',
                                       state=SetParamsForSearch.waiting_for_get_params_filter)
    dp.register_callback_query_handler(call_set_filter, text=['price_1', 'price_2', 'mileage_1', 'mileage_2'],
                                       state=SetParamsForSearch.waiting_for_params_filter)
    dp.register_message_handler(get_param_filter, state=SetParamsForSearch.waiting_for_get_params_filter)
